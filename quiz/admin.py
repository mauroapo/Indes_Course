from django.contrib import admin

from .models import (
    Quiz, Question, QuestionOption, QuizQuestion,
    StudentProgress, QuizAttempt, StudentAnswer,
)
class QuizInline(admin.TabularInline):
    """Inline for quizzes in module admin."""
    model = Quiz
    extra = 0
    fields = ['title', 'passing_score', 'max_attempts', 'order', 'is_published']
    ordering = ['order']


class QuestionOptionInline(admin.TabularInline):
    """Inline for question options."""
    model = QuestionOption
    extra = 4
    fields = ['option_text', 'is_correct', 'order']
    ordering = ['order']


class QuizQuestionInline(admin.TabularInline):
    """Inline for quiz questions."""
    model = QuizQuestion
    extra = 1
    fields = ['question', 'order']
    ordering = ['order']
    autocomplete_fields = ['question']


class StudentAnswerInline(admin.TabularInline):
    """Inline for student answers in quiz attempt."""
    model = StudentAnswer
    extra = 0
    fields = ['question', 'selected_option', 'text_answer', 'is_correct', 'points_earned']
    readonly_fields = ['question', 'selected_option', 'text_answer', 'is_correct', 'points_earned']
    can_delete = False

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Admin for Question model."""
    list_display = ['question_preview', 'course', 'question_type', 'points', 'created_at']
    list_filter = ['question_type', 'course', 'created_at']
    search_fields = ['question_text', 'course__name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [QuestionOptionInline]
    autocomplete_fields = ['course']
    
    fieldsets = (
        ('Question Details', {
            'fields': ('course', 'question_text', 'question_type', 'points')
        }),
        ('Feedback', {
            'fields': ('explanation',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def question_preview(self, obj):
        """Display shortened question text."""
        return obj.question_text[:60] + '...' if len(obj.question_text) > 60 else obj.question_text
    question_preview.short_description = 'Question'


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    """Admin for QuestionOption model."""
    list_display = ['option_text', 'question', 'is_correct', 'order']
    list_filter = ['is_correct']
    search_fields = ['option_text', 'question__question_text']
    autocomplete_fields = ['question']


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Admin for Quiz model."""
    list_display = ['title', 'module', 'passing_score', 'max_attempts', 'order', 'is_published', 'question_count']
    list_filter = ['is_published', 'module__course']
    search_fields = ['title', 'description', 'module__title']
    readonly_fields = ['created_at', 'updated_at', 'total_points']
    inlines = [QuizQuestionInline]
    autocomplete_fields = ['module']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('module', 'title', 'description', 'order')
        }),
        ('Quiz Settings', {
            'fields': ('passing_score', 'max_attempts', 'time_limit_minutes')
        }),
        ('Status', {
            'fields': ('is_published', 'created_at', 'updated_at', 'total_points')
        }),
    )
    
    def question_count(self, obj):
        """Display number of questions."""
        return obj.quiz_questions.count()
    question_count.short_description = 'Questions'


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    """Admin for QuizQuestion model."""
    list_display = ['quiz', 'question', 'order']
    list_filter = ['quiz__module__course']
    search_fields = ['quiz__title', 'question__question_text']
    autocomplete_fields = ['quiz', 'question']


@admin.register(StudentProgress)
class StudentProgressAdmin(admin.ModelAdmin):
    """Admin for StudentProgress model."""
    list_display = ['user', 'get_item', 'completed', 'score', 'completed_at']
    list_filter = ['completed', 'completed_at']
    search_fields = ['user__email', 'lesson__title', 'quiz__title']
    readonly_fields = ['completed_at']
    autocomplete_fields = ['user', 'lesson', 'quiz']
    
    def get_item(self, obj):
        """Display lesson or quiz."""
        return obj.lesson or obj.quiz
    get_item.short_description = 'Item'


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    """Admin for QuizAttempt model."""
    list_display = ['user', 'quiz', 'attempt_number', 'score', 'passed', 'started_at', 'submitted_at']
    list_filter = ['passed', 'started_at', 'quiz__module__course']
    search_fields = ['user__email', 'quiz__title']
    readonly_fields = ['started_at', 'submitted_at']
    inlines = [StudentAnswerInline]
    autocomplete_fields = ['user', 'quiz']
    
    fieldsets = (
        ('Attempt Information', {
            'fields': ('user', 'quiz', 'attempt_number')
        }),
        ('Results', {
            'fields': ('score', 'passed')
        }),
        ('Timing', {
            'fields': ('started_at', 'submitted_at')
        }),
    )


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    """Admin for StudentAnswer model."""
    list_display = ['attempt', 'question', 'is_correct', 'points_earned']
    list_filter = ['is_correct', 'attempt__quiz__module__course']
    search_fields = ['attempt__user__email', 'question__question_text']
    readonly_fields = ['attempt', 'question', 'selected_option', 'text_answer', 'is_correct', 'points_earned']
    autocomplete_fields = ['attempt', 'question']
