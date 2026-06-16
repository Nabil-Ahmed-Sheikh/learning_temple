from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Course(models.Model):
    LEVEL_CHOICES = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    tagline = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    certification_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Official certification this course prepares for, e.g. AWS SAA-C03",
    )
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="intermediate")
    icon = models.CharField(
        max_length=10, default="📘", help_text="Emoji shown on the course card"
    )
    accent_color = models.CharField(
        max_length=7, default="#6366f1", help_text="Hex color used for the course theme"
    )
    estimated_hours = models.PositiveIntegerField(default=10)
    mock_exam_question_count = models.PositiveIntegerField(
        default=20, help_text="Number of questions drawn for a mock exam"
    )
    mock_exam_duration_minutes = models.PositiveIntegerField(
        default=40, help_text="Time limit for a mock exam"
    )
    passing_score_percent = models.PositiveIntegerField(default=72)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("course_detail", kwargs={"slug": self.slug})

    @property
    def lesson_count(self):
        return Lesson.objects.filter(topic__module__course=self).count()

    @property
    def topic_count(self):
        return Topic.objects.filter(module__course=self).count()

    @property
    def question_count(self):
        return self.questions.count()


class Module(models.Model):
    """A top-level section of a course (e.g. 'Compute Services')."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("course", "title")]

    def __str__(self):
        return f"{self.course.title} – {self.title}"


class Topic(models.Model):
    """A topic inside a module. Topic quizzes are scoped to a topic."""

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="topics")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("module", "slug")]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def course(self):
        return self.module.course

    def get_absolute_url(self):
        return reverse(
            "topic_detail",
            kwargs={"course_slug": self.course.slug, "topic_slug": self.slug},
        )


class Lesson(models.Model):
    """A text lesson inside a topic. Content is written in Markdown."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, blank=True)
    content = models.TextField(help_text="Markdown content")
    order = models.PositiveIntegerField(default=0)
    estimated_minutes = models.PositiveIntegerField(default=10)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("topic", "slug")]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def course(self):
        return self.topic.module.course

    def get_absolute_url(self):
        return reverse(
            "lesson_detail",
            kwargs={
                "course_slug": self.course.slug,
                "topic_slug": self.topic.slug,
                "lesson_slug": self.slug,
            },
        )


class Enrollment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "course")]

    def __str__(self):
        return f"{self.user} → {self.course}"

    @property
    def progress_percent(self):
        total = self.course.lesson_count
        if not total:
            return 0
        done = LessonProgress.objects.filter(
            user=self.user, lesson__topic__module__course=self.course
        ).count()
        return round(done * 100 / total)


class LessonProgress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_progress"
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "lesson")]

    def __str__(self):
        return f"{self.user} ✓ {self.lesson}"
