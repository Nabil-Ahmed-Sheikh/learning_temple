from django.contrib import admin

from .models import Course, Enrollment, Lesson, LessonProgress, Module, Topic


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 0


class TopicInline(admin.TabularInline):
    model = Topic
    extra = 0


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0
    fields = ["title", "order", "estimated_minutes"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["title", "certification_name", "level", "is_published"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [ModuleInline]


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ["title", "course", "order"]
    list_filter = ["course"]
    inlines = [TopicInline]


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ["title", "module", "order"]
    list_filter = ["module__course"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ["title", "topic", "order", "estimated_minutes"]
    list_filter = ["topic__module__course"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["user", "course", "enrolled_at"]


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ["user", "lesson", "completed_at"]
