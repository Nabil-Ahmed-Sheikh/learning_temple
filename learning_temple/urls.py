from django.contrib import admin
from django.urls import include, path

from accounts import views as account_views
from courses import views as course_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", account_views.signup, name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("dashboard/", course_views.dashboard, name="dashboard"),
    path("", include("courses.urls")),
    path("", include("quizzes.urls")),
]
