from django.contrib import admin

from .models import AttemptAnswer, Choice, Question, QuizAttempt


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["short_text", "course", "topic", "difficulty", "is_active"]
    list_filter = ["course", "topic", "difficulty", "is_active"]
    search_fields = ["text"]
    inlines = [ChoiceInline]

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:90]


class AttemptAnswerInline(admin.TabularInline):
    model = AttemptAnswer
    extra = 0
    readonly_fields = ["question", "selected_choice", "is_correct"]


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ["user", "course", "mode", "score", "total", "started_at", "completed_at"]
    list_filter = ["mode", "course"]
    inlines = [AttemptAnswerInline]
