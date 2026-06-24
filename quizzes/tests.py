from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from courses.models import Course, Enrollment, Module, Topic
from quizzes import analytics
from quizzes.models import AttemptAnswer, Choice, Question, QuizAttempt


def make_question(course, topic, text, correct_text="A"):
    q = Question.objects.create(course=course, topic=topic, text=text)
    correct = Choice.objects.create(question=q, text=correct_text, is_correct=True, order=0)
    Choice.objects.create(question=q, text="wrong", is_correct=False, order=1)
    return q, correct


class QuizFlowTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(
            title="AWS", description="d", mock_exam_question_count=3,
            mock_exam_duration_minutes=10, passing_score_percent=60,
        )
        self.module = Module.objects.create(course=self.course, title="M1")
        self.topic = Topic.objects.create(module=self.module, title="Topic A")
        self.other_topic = Topic.objects.create(module=self.module, title="Topic B")
        self.questions = []
        for i in range(5):
            topic = self.topic if i < 3 else self.other_topic
            self.questions.append(make_question(self.course, topic, f"Q{i}"))
        self.user = User.objects.create_user("learner", password="pw12345!")
        Enrollment.objects.create(user=self.user, course=self.course)
        self.client.login(username="learner", password="pw12345!")

    def _answer(self, attempt, correctly=True):
        """Submit answers to an in-progress attempt; returns the redirect response."""
        data = {}
        for q in attempt.questions.all():
            correct = q.choices.get(is_correct=True)
            wrong = q.choices.filter(is_correct=False).first()
            data[f"question_{q.id}"] = (correct if correctly else wrong).id
        return self.client.post(reverse("take_quiz", kwargs={"attempt_id": attempt.id}), data)

    def test_topic_quiz_only_draws_topic_questions(self):
        resp = self.client.post(
            reverse("start_topic_quiz",
                    kwargs={"course_slug": self.course.slug, "topic_slug": self.topic.slug})
        )
        self.assertEqual(resp.status_code, 302)
        attempt = QuizAttempt.objects.latest("started_at")
        self.assertEqual(attempt.mode, QuizAttempt.MODE_TOPIC)
        # all drawn questions belong to the requested topic
        self.assertTrue(all(q.topic_id == self.topic.id for q in attempt.questions.all()))

    def test_mock_exam_scoring_and_pass(self):
        resp = self.client.post(
            reverse("start_mock_exam", kwargs={"course_slug": self.course.slug})
        )
        attempt = QuizAttempt.objects.latest("started_at")
        self.assertEqual(attempt.mode, QuizAttempt.MODE_MOCK)
        self.assertEqual(attempt.total, 3)
        self.assertEqual(attempt.duration_minutes, 10)
        self._answer(attempt, correctly=True)
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 3)
        self.assertEqual(attempt.percent, 100)
        self.assertTrue(attempt.passed)

    def test_mock_exam_fail(self):
        self.client.post(reverse("start_mock_exam", kwargs={"course_slug": self.course.slug}))
        attempt = QuizAttempt.objects.latest("started_at")
        self._answer(attempt, correctly=False)
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)
        self.assertFalse(attempt.passed)

    def test_abandon_deletes_attempt(self):
        self.client.post(reverse("start_course_quiz", kwargs={"course_slug": self.course.slug}))
        attempt = QuizAttempt.objects.latest("started_at")
        self.client.post(reverse("abandon_quiz", kwargs={"attempt_id": attempt.id}))
        self.assertFalse(QuizAttempt.objects.filter(id=attempt.id).exists())

    def test_completed_attempt_redirects_to_result(self):
        self.client.post(reverse("start_course_quiz", kwargs={"course_slug": self.course.slug}))
        attempt = QuizAttempt.objects.latest("started_at")
        self._answer(attempt, correctly=True)
        # re-opening the take page redirects to result
        resp = self.client.get(reverse("take_quiz", kwargs={"attempt_id": attempt.id}))
        self.assertRedirects = resp.status_code == 302
        self.assertTrue(resp.url.endswith("/result/"))


class AnalyticsTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title="AWS", description="d", passing_score_percent=70)
        self.module = Module.objects.create(course=self.course, title="M1")
        self.topic_a = Topic.objects.create(module=self.module, title="Topic A")
        self.topic_b = Topic.objects.create(module=self.module, title="Topic B")
        self.qa1, _ = make_question(self.course, self.topic_a, "A1")
        self.qa2, _ = make_question(self.course, self.topic_a, "A2")
        self.qb1, _ = make_question(self.course, self.topic_b, "B1")
        self.user = User.objects.create_user("u", password="pw")

    def _record(self, question, is_correct):
        attempt = QuizAttempt.objects.create(
            user=self.user, course=self.course, mode=QuizAttempt.MODE_TOPIC,
            total=1, score=1 if is_correct else 0,
        )
        attempt.completed_at = attempt.started_at
        attempt.save()
        attempt.questions.add(question)
        AttemptAnswer.objects.create(
            attempt=attempt, question=question,
            selected_choice=question.choices.get(is_correct=is_correct),
            is_correct=is_correct,
        )
        return attempt

    def test_topic_performance_and_weakness(self):
        self._record(self.qa1, True)
        self._record(self.qa2, False)   # topic A: 1/2 = 50% → weak
        self._record(self.qb1, True)    # topic B: 1/1 = 100% → strong
        rows = {r["topic"].title: r for r in analytics.topic_performance(self.user, self.course)}
        self.assertEqual(rows["Topic A"]["percent"], 50)
        self.assertTrue(rows["Topic A"]["is_weak"])
        self.assertEqual(rows["Topic B"]["percent"], 100)
        self.assertFalse(rows["Topic B"]["is_weak"])

    def test_latest_answer_wins(self):
        self._record(self.qa1, False)
        self._record(self.qa1, True)  # later attempt is correct → should count as correct
        rows = {r["topic"].title: r for r in analytics.topic_performance(self.user, self.course)}
        self.assertEqual(rows["Topic A"]["answered"], 1)
        self.assertEqual(rows["Topic A"]["correct"], 1)

    def test_wrong_question_ids(self):
        self._record(self.qa1, False)
        self._record(self.qb1, True)
        wrong = analytics.wrong_question_ids(self.user, self.course)
        self.assertIn(self.qa1.id, wrong)
        self.assertNotIn(self.qb1.id, wrong)

    def test_wrong_question_ids_respects_latest(self):
        self._record(self.qa1, False)
        self._record(self.qa1, True)  # fixed it
        self.assertNotIn(self.qa1.id, analytics.wrong_question_ids(self.user, self.course))


class ReviewQuizTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title="AWS", description="d")
        self.module = Module.objects.create(course=self.course, title="M1")
        self.topic = Topic.objects.create(module=self.module, title="Topic A")
        self.q1, _ = make_question(self.course, self.topic, "Q1")
        self.q2, _ = make_question(self.course, self.topic, "Q2")
        self.user = User.objects.create_user("learner", password="pw12345!")
        Enrollment.objects.create(user=self.user, course=self.course)
        self.client.login(username="learner", password="pw12345!")

    def test_review_with_no_wrong_answers_redirects_to_hub(self):
        resp = self.client.post(
            reverse("start_review_quiz", kwargs={"course_slug": self.course.slug})
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.url.endswith(reverse("quiz_hub", kwargs={"course_slug": self.course.slug})))
        self.assertFalse(QuizAttempt.objects.filter(mode=QuizAttempt.MODE_REVIEW).exists())

    def test_review_draws_only_missed_questions(self):
        # take a course quiz and get q1 wrong, q2 right
        self.client.post(reverse("start_course_quiz", kwargs={"course_slug": self.course.slug}))
        attempt = QuizAttempt.objects.latest("started_at")
        data = {}
        for q in attempt.questions.all():
            target_correct = q.id == self.q2.id
            ch = q.choices.get(is_correct=target_correct)
            data[f"question_{q.id}"] = ch.id
        self.client.post(reverse("take_quiz", kwargs={"attempt_id": attempt.id}), data)

        resp = self.client.post(
            reverse("start_review_quiz", kwargs={"course_slug": self.course.slug})
        )
        self.assertEqual(resp.status_code, 302)
        review = QuizAttempt.objects.filter(mode=QuizAttempt.MODE_REVIEW).latest("started_at")
        ids = list(review.questions.values_list("id", flat=True))
        self.assertEqual(ids, [self.q1.id])

    def test_analytics_page_renders(self):
        self.assertEqual(
            self.client.get(reverse("course_analytics", kwargs={"course_slug": self.course.slug})).status_code,
            200,
        )
