import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from courses.models import Course, Topic

from . import analytics
from .models import AttemptAnswer, Choice, Question, QuizAttempt

TOPIC_QUIZ_SIZE = 10
COURSE_QUIZ_SIZE = 15
REVIEW_QUIZ_SIZE = 15


def _pick_questions(queryset, count):
    ids = list(queryset.values_list("id", flat=True))
    random.shuffle(ids)
    return Question.objects.filter(id__in=ids[:count])


@login_required
def quiz_hub(request, course_slug):
    """Practice hub for a course: topic quizzes, course quiz and mock exam."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    topics = (
        Topic.objects.filter(module__course=course)
        .select_related("module")
        .order_by("module__order", "order")
    )
    topic_rows = []
    for topic in topics:
        n = topic.questions.filter(is_active=True).count()
        topic_rows.append({"topic": topic, "question_count": n})
    in_progress = QuizAttempt.objects.filter(
        user=request.user, course=course, completed_at__isnull=True
    ).first()
    review_pool_count = len(analytics.wrong_question_ids(request.user, course))
    return render(
        request,
        "quizzes/quiz_hub.html",
        {
            "course": course,
            "topic_rows": topic_rows,
            "total_questions": course.questions.filter(is_active=True).count(),
            "in_progress": in_progress,
            "topic_quiz_size": TOPIC_QUIZ_SIZE,
            "course_quiz_size": COURSE_QUIZ_SIZE,
            "review_pool_count": review_pool_count,
            "review_quiz_size": REVIEW_QUIZ_SIZE,
        },
    )


@login_required
def start_topic_quiz(request, course_slug, topic_slug):
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    topic = get_object_or_404(Topic, module__course=course, slug=topic_slug)
    if request.method != "POST":
        return redirect("quiz_hub", course_slug=course.slug)
    pool = topic.questions.filter(is_active=True)
    if not pool.exists():
        messages.warning(request, "No questions are available for this topic yet.")
        return redirect("quiz_hub", course_slug=course.slug)
    attempt = QuizAttempt.objects.create(
        user=request.user, course=course, topic=topic, mode=QuizAttempt.MODE_TOPIC
    )
    attempt.questions.set(_pick_questions(pool, TOPIC_QUIZ_SIZE))
    attempt.total = attempt.questions.count()
    attempt.save(update_fields=["total"])
    return redirect("take_quiz", attempt_id=attempt.id)


@login_required
def start_course_quiz(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    if request.method != "POST":
        return redirect("quiz_hub", course_slug=course.slug)
    pool = course.questions.filter(is_active=True)
    if not pool.exists():
        messages.warning(request, "No questions are available for this course yet.")
        return redirect("quiz_hub", course_slug=course.slug)
    attempt = QuizAttempt.objects.create(
        user=request.user, course=course, mode=QuizAttempt.MODE_COURSE
    )
    attempt.questions.set(_pick_questions(pool, COURSE_QUIZ_SIZE))
    attempt.total = attempt.questions.count()
    attempt.save(update_fields=["total"])
    return redirect("take_quiz", attempt_id=attempt.id)


@login_required
def start_mock_exam(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    if request.method != "POST":
        return redirect("quiz_hub", course_slug=course.slug)
    pool = course.questions.filter(is_active=True)
    if not pool.exists():
        messages.warning(request, "No questions are available for this course yet.")
        return redirect("quiz_hub", course_slug=course.slug)
    attempt = QuizAttempt.objects.create(
        user=request.user,
        course=course,
        mode=QuizAttempt.MODE_MOCK,
        duration_minutes=course.mock_exam_duration_minutes,
    )
    attempt.questions.set(_pick_questions(pool, course.mock_exam_question_count))
    attempt.total = attempt.questions.count()
    attempt.save(update_fields=["total"])
    return redirect("take_quiz", attempt_id=attempt.id)


@login_required
def start_review_quiz(request, course_slug):
    """Quiz built from questions the learner most recently answered incorrectly."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    if request.method != "POST":
        return redirect("quiz_hub", course_slug=course.slug)
    wrong_ids = analytics.wrong_question_ids(request.user, course)
    pool = Question.objects.filter(id__in=wrong_ids, is_active=True)
    if not pool.exists():
        messages.success(
            request,
            "You have no questions to review — every question you've answered is correct. "
            "Take a quiz to build your review set.",
        )
        return redirect("quiz_hub", course_slug=course.slug)
    attempt = QuizAttempt.objects.create(
        user=request.user, course=course, mode=QuizAttempt.MODE_REVIEW
    )
    attempt.questions.set(_pick_questions(pool, REVIEW_QUIZ_SIZE))
    attempt.total = attempt.questions.count()
    attempt.save(update_fields=["total"])
    return redirect("take_quiz", attempt_id=attempt.id)


@login_required
def course_analytics(request, course_slug):
    """Per-topic mastery breakdown for a course."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    summary = analytics.course_summary(request.user, course)
    return render(
        request,
        "quizzes/analytics.html",
        {"course": course, "summary": summary},
    )


@login_required
def take_quiz(request, attempt_id):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("course", "topic"),
        id=attempt_id,
        user=request.user,
    )
    if attempt.is_completed:
        return redirect("quiz_result", attempt_id=attempt.id)

    questions = attempt.questions.prefetch_related("choices").all()

    seconds_left = None
    if attempt.duration_minutes:
        deadline = attempt.started_at + timezone.timedelta(minutes=attempt.duration_minutes)
        seconds_left = max(0, int((deadline - timezone.now()).total_seconds()))

    if request.method == "POST":
        score = 0
        for question in questions:
            choice_id = request.POST.get(f"question_{question.id}")
            selected = None
            correct = False
            if choice_id:
                selected = Choice.objects.filter(id=choice_id, question=question).first()
                correct = bool(selected and selected.is_correct)
            AttemptAnswer.objects.update_or_create(
                attempt=attempt,
                question=question,
                defaults={"selected_choice": selected, "is_correct": correct},
            )
            if correct:
                score += 1
        attempt.score = score
        attempt.completed_at = timezone.now()
        attempt.save(update_fields=["score", "completed_at"])
        return redirect("quiz_result", attempt_id=attempt.id)

    return render(
        request,
        "quizzes/take_quiz.html",
        {
            "attempt": attempt,
            "questions": questions,
            "seconds_left": seconds_left,
        },
    )


@login_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("course", "topic"),
        id=attempt_id,
        user=request.user,
    )
    if not attempt.is_completed:
        return redirect("take_quiz", attempt_id=attempt.id)
    answers = (
        attempt.answers.select_related("question", "selected_choice")
        .prefetch_related("question__choices")
        .order_by("id")
    )
    return render(
        request,
        "quizzes/quiz_result.html",
        {"attempt": attempt, "answers": answers},
    )


@login_required
def abandon_quiz(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    if request.method == "POST" and not attempt.is_completed:
        course_slug = attempt.course.slug
        attempt.delete()
        return redirect("quiz_hub", course_slug=course_slug)
    return redirect("quiz_hub", course_slug=attempt.course.slug)


@login_required
def attempt_history(request):
    attempts = QuizAttempt.objects.filter(
        user=request.user, completed_at__isnull=False
    ).select_related("course", "topic")
    return render(request, "quizzes/history.html", {"attempts": attempts})
