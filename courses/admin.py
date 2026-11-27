from django.contrib import admin

from quiz.admin import QuizInline
from .models import Course, Enrollment, Module, Lesson
class ModuleInline(admin.TabularInline):
    """Inline for modules in course admin."""
    model = Module
    extra = 1
    fields = ['title', 'order', 'is_published']
    ordering = ['order']


class LessonInline(admin.TabularInline):
    """Inline for lessons in module admin."""
    model = Lesson
    extra = 1
    fields = ['title', 'duration_minutes', 'order', 'is_published']
    ordering = ['order']

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin for Course model."""
    list_display = ['name', 'price', 'is_active', 'created_at', 'module_count']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']
    inlines = [ModuleInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'price', 'image_url')
        }),
        ('Status', {
            'fields': ('is_active', 'created_at')
        }),
    )
    
    def module_count(self, obj):
        """Display number of modules."""
        return obj.modules.count()
    module_count.short_description = 'Modules'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Admin for Enrollment model."""
    list_display = ['user', 'course', 'source', 'acquired_at']
    list_filter = ['source', 'acquired_at']
    search_fields = ['user__email', 'course__name']
    readonly_fields = ['acquired_at']
    autocomplete_fields = ['user', 'course']


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    """Admin for Module model."""
    list_display = ['title', 'course', 'order', 'is_published', 'lesson_count', 'quiz_count']
    list_filter = ['is_published', 'course']
    search_fields = ['title', 'description', 'course__name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [LessonInline, QuizInline]
    autocomplete_fields = ['course']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('course', 'title', 'description', 'order')
        }),
        ('Status', {
            'fields': ('is_published', 'created_at', 'updated_at')
        }),
    )
    
    def lesson_count(self, obj):
        """Display number of lessons."""
        return obj.lessons.count()
    lesson_count.short_description = 'Lessons'
    
    def quiz_count(self, obj):
        """Display number of quizzes."""
        return obj.quizzes.count()
    quiz_count.short_description = 'Quizzes'


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    """Admin for Lesson model."""
    list_display = ['title', 'module', 'order', 'duration_minutes', 'is_published']
    list_filter = ['is_published', 'module__course']
    search_fields = ['title', 'content', 'module__title']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['module']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('module', 'title', 'content', 'order')
        }),
        ('Media', {
            'fields': ('video_url', 'duration_minutes'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_published', 'created_at', 'updated_at')
        }),
    )
    
    class Media:
        css = {
            'all': ('https://cdn.ckeditor.com/4.20.1/standard/ckeditor.css',)
        }
        js = (
            'https://cdn.ckeditor.com/4.20.1/standard/ckeditor.js',
            'https://cdn.ckeditor.com/4.20.1/standard/adapters/jquery.js',
        )
