"""Learner performance analytics derived from completed quiz attempts.

All functions operate on *completed* attempts only and treat a question's
most recent answer as the learner's current standing on that question.
"""

from courses.models import Topic

from .models import AttemptAnswer


def _latest_answers(user, course):
    """Return a dict of {question_id: AttemptAnswer} keyed by the user's most
    recent completed answer for each question in the course."""
    answers = (
        AttemptAnswer.objects.filter(
            attempt__user=user,
            attempt__course=course,
            attempt__completed_at__isnull=False,
        )
        .select_related("question", "question__topic")
        .order_by("-attempt__started_at", "-id")
    )
    latest = {}
    for answer in answers:
        if answer.question_id not in latest:
            latest[answer.question_id] = answer
    return latest


def topic_performance(user, course, weak_threshold=70):
    """Per-topic mastery for a learner, ordered by curriculum order.

    Returns a list of dicts: {topic, answered, correct, total_questions,
    percent, attempted (bool), is_weak (bool)}.
    """
    latest = _latest_answers(user, course)

    # Aggregate latest answers by topic.
    by_topic = {}  # topic_id -> [answered, correct]
    for answer in latest.values():
        topic_id = answer.question.topic_id
        if topic_id is None:
            continue
        bucket = by_topic.setdefault(topic_id, [0, 0])
        bucket[0] += 1
        if answer.is_correct:
            bucket[1] += 1

    topics = (
        Topic.objects.filter(module__course=course)
        .select_related("module")
        .order_by("module__order", "order")
    )

    rows = []
    for topic in topics:
        answered, correct = by_topic.get(topic.id, (0, 0))
        total_questions = topic.questions.filter(is_active=True).count()
        attempted = answered > 0
        percent = round(correct * 100 / answered) if answered else 0
        rows.append(
            {
                "topic": topic,
                "answered": answered,
                "correct": correct,
                "total_questions": total_questions,
                "percent": percent,
                "attempted": attempted,
                "is_weak": attempted and percent < weak_threshold,
            }
        )
    return rows


def course_summary(user, course, weak_threshold=70):
    """High-level numbers for a course: overall mastery and weak-topic count."""
    rows = topic_performance(user, course, weak_threshold)
    answered = sum(r["answered"] for r in rows)
    correct = sum(r["correct"] for r in rows)
    return {
        "answered": answered,
        "correct": correct,
        "percent": round(correct * 100 / answered) if answered else 0,
        "weak_topics": [r for r in rows if r["is_weak"]],
        "attempted_topics": sum(1 for r in rows if r["attempted"]),
        "total_topics": len(rows),
        "rows": rows,
    }


def wrong_question_ids(user, course):
    """Question ids whose most recent completed answer was incorrect (or skipped)."""
    latest = _latest_answers(user, course)
    return [qid for qid, answer in latest.items() if not answer.is_correct]


def weak_course_summaries(user, enrollments, weak_threshold=70):
    """List of {course, summary} for enrollments that have at least one
    answered question — used by the dashboard focus-areas widget."""
    results = []
    for enrollment in enrollments:
        summary = course_summary(user, enrollment.course, weak_threshold)
        if summary["answered"]:
            results.append({"course": enrollment.course, "summary": summary})
    return results
