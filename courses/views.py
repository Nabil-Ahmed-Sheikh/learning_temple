from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render

from quizzes.models import QuizAttempt

from .models import Course, Enrollment, Lesson, LessonProgress, Module, Topic


def home(request):
    courses = Course.objects.filter(is_published=True)
    return render(request, "courses/home.html", {"courses": courses})


def course_list(request):
    courses = Course.objects.filter(is_published=True)
    enrolled_ids = set()
    if request.user.is_authenticated:
        enrolled_ids = set(
            Enrollment.objects.filter(user=request.user).values_list("course_id", flat=True)
        )
    return render(
        request,
        "courses/course_list.html",
        {"courses": courses, "enrolled_ids": enrolled_ids},
    )


def course_detail(request, slug):
    course = get_object_or_404(
        Course.objects.prefetch_related(
            Prefetch("modules", queryset=Module.objects.prefetch_related("topics__lessons"))
        ),
        slug=slug,
        is_published=True,
    )
    is_enrolled = False
    completed_lesson_ids = set()
    if request.user.is_authenticated:
        is_enrolled = Enrollment.objects.filter(user=request.user, course=course).exists()
        completed_lesson_ids = set(
            LessonProgress.objects.filter(
                user=request.user, lesson__topic__module__course=course
            ).values_list("lesson_id", flat=True)
        )
    return render(
        request,
        "courses/course_detail.html",
        {
            "course": course,
            "is_enrolled": is_enrolled,
            "completed_lesson_ids": completed_lesson_ids,
        },
    )


@login_required
def enroll(request, slug):
    course = get_object_or_404(Course, slug=slug, is_published=True)
    if request.method == "POST":
        Enrollment.objects.get_or_create(user=request.user, course=course)
    return redirect(course.get_absolute_url())


def topic_detail(request, course_slug, topic_slug):
    topic = get_object_or_404(
        Topic.objects.select_related("module__course").prefetch_related("lessons"),
        module__course__slug=course_slug,
        slug=topic_slug,
    )
    completed_lesson_ids = set()
    if request.user.is_authenticated:
        completed_lesson_ids = set(
            LessonProgress.objects.filter(
                user=request.user, lesson__topic=topic
            ).values_list("lesson_id", flat=True)
        )
    return render(
        request,
        "courses/topic_detail.html",
        {
            "topic": topic,
            "course": topic.course,
            "completed_lesson_ids": completed_lesson_ids,
            "question_count": topic.questions.filter(is_active=True).count(),
        },
    )


def lesson_detail(request, course_slug, topic_slug, lesson_slug):
    lesson = get_object_or_404(
        Lesson.objects.select_related("topic__module__course"),
        topic__module__course__slug=course_slug,
        topic__slug=topic_slug,
        slug=lesson_slug,
    )
    topic = lesson.topic
    lessons = list(topic.lessons.all())
    idx = lessons.index(lesson)
    prev_lesson = lessons[idx - 1] if idx > 0 else None
    next_lesson = lessons[idx + 1] if idx < len(lessons) - 1 else None
    is_completed = False
    if request.user.is_authenticated:
        is_completed = LessonProgress.objects.filter(
            user=request.user, lesson=lesson
        ).exists()
    return render(
        request,
        "courses/lesson_detail.html",
        {
            "lesson": lesson,
            "topic": topic,
            "course": topic.course,
            "prev_lesson": prev_lesson,
            "next_lesson": next_lesson,
            "is_completed": is_completed,
        },
    )


@login_required
def complete_lesson(request, course_slug, topic_slug, lesson_slug):
    lesson = get_object_or_404(
        Lesson,
        topic__module__course__slug=course_slug,
        topic__slug=topic_slug,
        slug=lesson_slug,
    )
    if request.method == "POST":
        LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
        Enrollment.objects.get_or_create(user=request.user, course=lesson.course)
        next_url = request.POST.get("next")
        if next_url:
            return redirect(next_url)
    return redirect(lesson.get_absolute_url())


@login_required
def dashboard(request):
    from quizzes import analytics

    enrollments = list(
        Enrollment.objects.filter(user=request.user).select_related("course")
    )
    recent_attempts = (
        QuizAttempt.objects.filter(user=request.user, completed_at__isnull=False)
        .select_related("course", "topic")[:10]
    )
    attempts_taken = QuizAttempt.objects.filter(
        user=request.user, completed_at__isnull=False
    ).count()
    lessons_done = LessonProgress.objects.filter(user=request.user).count()
    course_summaries = analytics.weak_course_summaries(request.user, enrollments)
    return render(
        request,
        "courses/dashboard.html",
        {
            "enrollments": enrollments,
            "recent_attempts": recent_attempts,
            "attempts_taken": attempts_taken,
            "lessons_done": lessons_done,
            "course_summaries": course_summaries,
        },
    )
