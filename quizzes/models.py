from django.conf import settings
from django.db import models

from courses.models import Course, Topic


class Question(models.Model):
    DIFFICULTY_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="questions")
    topic = models.ForeignKey(
        Topic,
        on_delete=models.SET_NULL,
        related_name="questions",
        null=True,
        blank=True,
        help_text="Topic this question belongs to (used for topic quizzes)",
    )
    text = models.TextField()
    explanation = models.TextField(
        blank=True, help_text="Shown after answering — why the correct answer is right"
    )
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="medium")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text[:80]


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.text[:80]


class QuizAttempt(models.Model):
    MODE_TOPIC = "topic_quiz"
    MODE_COURSE = "course_quiz"
    MODE_MOCK = "mock_exam"
    MODE_REVIEW = "review_quiz"
    MODE_CHOICES = [
        (MODE_TOPIC, "Topic Quiz"),
        (MODE_COURSE, "Course Quiz"),
        (MODE_MOCK, "Mock Exam"),
        (MODE_REVIEW, "Weak-Area Review"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="quiz_attempts")
    topic = models.ForeignKey(
        Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="quiz_attempts"
    )
    mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    questions = models.ManyToManyField(Question, related_name="attempts")
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(
        null=True, blank=True, help_text="Time limit (mock exams only)"
    )
    score = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.user} – {self.get_mode_display()} – {self.course}"

    @property
    def is_completed(self):
        return self.completed_at is not None

    @property
    def percent(self):
        return round(self.score * 100 / self.total) if self.total else 0

    @property
    def passed(self):
        return self.percent >= self.course.passing_score_percent


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_choice = models.ForeignKey(
        Choice, on_delete=models.SET_NULL, null=True, blank=True
    )
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = [("attempt", "question")]

    def __str__(self):
        return f"{self.attempt_id} – Q{self.question_id}"
