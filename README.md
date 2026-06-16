# ⛩️ Learning Temple

A text-based learning platform (think Udemy, minus the videos) focused on **certification preparation**. Read dense, focused lessons, then prove your knowledge with topic quizzes, course quizzes, and timed mock exams.

Built with **Django 5** and **SQLite** (swappable for any other database later — e.g. Django 6 / PostgreSQL).

## Features

- **Courses → Modules → Topics → Lessons** — all content is Markdown-based text, rendered with a clean reading layout.
- **Topic quizzes** — up to 10 random questions scoped to a single topic, untimed, with detailed answer explanations.
- **Course quizzes** — 15 random questions drawn from the whole course bank.
- **Mock exams** — timed (with a live countdown), randomized question sets, pass/fail verdict against the course's pass mark, and full answer review.
- **Progress tracking** — enrollments, per-lesson completion, per-course progress bars, and a full quiz/exam attempt history on the dashboard.
- **Accounts** — signup, login, logout.
- **Modern frontend** — dark glassmorphism design, gradient accents, responsive layout, no frontend build step required.
- **Admin-driven content** — add courses, modules, topics, lessons, and questions (with inline choices) from the Django admin.

## Included course

- **AWS Certified Solutions Architect – Associate (SAA-C03)** — 7 modules, 14 topics, 15 lessons, and a 63-question exam-style question bank, seeded via a management command. More courses can be added through the admin or new seed commands.

## Getting started

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up the database (SQLite)
python manage.py migrate

# 3. Seed the AWS SAA course (idempotent — safe to re-run)
python manage.py seed_aws_saa

# 4. Create an admin user (optional, for /admin)
python manage.py createsuperuser

# 5. Run
python manage.py runserver
```

Then open http://127.0.0.1:8000 — sign up, enroll in the AWS SAA course, and start studying.

## Project layout

```
learning_temple/   # Django project (settings, root urls)
courses/           # Course, Module, Topic, Lesson, Enrollment, LessonProgress
  management/commands/seed_aws_saa.py   # AWS SAA content + question bank
quizzes/           # Question, Choice, QuizAttempt, AttemptAnswer + quiz flows
accounts/          # Signup view
templates/         # All HTML templates
static/css/        # Design system (style.css)
```

## Adding a new course

1. Create the `Course`, `Module`s, `Topic`s, and `Lesson`s in `/admin` (lesson content is Markdown), or
2. Copy `courses/management/commands/seed_aws_saa.py` as a template for a new seed command.

Questions are attached to a course and (optionally) a topic; topic-level questions power topic quizzes, and the whole course bank powers course quizzes and mock exams. Mock exam length, duration, and pass mark are configurable per course.
