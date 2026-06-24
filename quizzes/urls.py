from django.urls import path

from . import views

urlpatterns = [
    path("practice/<slug:course_slug>/", views.quiz_hub, name="quiz_hub"),
    path(
        "practice/<slug:course_slug>/topic/<slug:topic_slug>/start/",
        views.start_topic_quiz,
        name="start_topic_quiz",
    ),
    path(
        "practice/<slug:course_slug>/course-quiz/start/",
        views.start_course_quiz,
        name="start_course_quiz",
    ),
    path(
        "practice/<slug:course_slug>/mock-exam/start/",
        views.start_mock_exam,
        name="start_mock_exam",
    ),
    path(
        "practice/<slug:course_slug>/review/start/",
        views.start_review_quiz,
        name="start_review_quiz",
    ),
    path(
        "practice/<slug:course_slug>/analytics/",
        views.course_analytics,
        name="course_analytics",
    ),
    path("quiz/<int:attempt_id>/", views.take_quiz, name="take_quiz"),
    path("quiz/<int:attempt_id>/result/", views.quiz_result, name="quiz_result"),
    path("quiz/<int:attempt_id>/abandon/", views.abandon_quiz, name="abandon_quiz"),
    path("history/", views.attempt_history, name="attempt_history"),
]
