from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from courses.models import (
    Course,
    Enrollment,
    Lesson,
    LessonProgress,
    Module,
    Topic,
)


class CourseModelTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title="Test Cert", description="desc")
        self.module = Module.objects.create(course=self.course, title="Module 1")
        self.topic = Topic.objects.create(module=self.module, title="Topic A")
        self.l1 = Lesson.objects.create(topic=self.topic, title="L1", content="x")
        self.l2 = Lesson.objects.create(topic=self.topic, title="L2", content="y")

    def test_slugs_autogenerate(self):
        self.assertEqual(self.course.slug, "test-cert")
        self.assertEqual(self.topic.slug, "topic-a")
        self.assertEqual(self.l1.slug, "l1")

    def test_counts(self):
        self.assertEqual(self.course.lesson_count, 2)
        self.assertEqual(self.course.topic_count, 1)

    def test_lesson_course_shortcut(self):
        self.assertEqual(self.l1.course, self.course)

    def test_progress_percent(self):
        user = User.objects.create_user("u", password="pw")
        enrollment = Enrollment.objects.create(user=user, course=self.course)
        self.assertEqual(enrollment.progress_percent, 0)
        LessonProgress.objects.create(user=user, lesson=self.l1)
        self.assertEqual(enrollment.progress_percent, 50)
        LessonProgress.objects.create(user=user, lesson=self.l2)
        self.assertEqual(enrollment.progress_percent, 100)


class CourseViewTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title="Test Cert", description="desc")
        self.module = Module.objects.create(course=self.course, title="M1")
        self.topic = Topic.objects.create(module=self.module, title="Topic A")
        self.lesson = Lesson.objects.create(topic=self.topic, title="L1", content="hello")
        self.user = User.objects.create_user("learner", password="pw12345!")

    def test_public_pages_render(self):
        for name, kwargs in [
            ("home", {}),
            ("course_list", {}),
            ("course_detail", {"slug": self.course.slug}),
        ]:
            self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 200)

    def test_enroll_requires_login(self):
        resp = self.client.post(reverse("enroll", kwargs={"slug": self.course.slug}))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp.url)

    def test_enroll_and_complete_lesson(self):
        self.client.login(username="learner", password="pw12345!")
        self.client.post(reverse("enroll", kwargs={"slug": self.course.slug}))
        self.assertTrue(Enrollment.objects.filter(user=self.user, course=self.course).exists())

        url = reverse(
            "complete_lesson",
            kwargs={
                "course_slug": self.course.slug,
                "topic_slug": self.topic.slug,
                "lesson_slug": self.lesson.slug,
            },
        )
        self.client.post(url)
        self.assertTrue(LessonProgress.objects.filter(user=self.user, lesson=self.lesson).exists())

    def test_signup_creates_user_and_logs_in(self):
        resp = self.client.post(
            reverse("signup"),
            {"username": "newbie", "password1": "Str0ngPass!234", "password2": "Str0ngPass!234"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(username="newbie").exists())
        # now authenticated → dashboard reachable
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
