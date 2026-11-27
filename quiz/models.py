from django.conf import settings
from django.db import models


class Question(models.Model):
    """Reusable question for quizzes."""

    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('short_answer', 'Short Answer'),
    ]

    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name='Curso',
        help_text='For organization purposes'
    )
    question_text = models.TextField(verbose_name='Pergunta')
    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPE_CHOICES,
        default='multiple_choice',
        verbose_name='Tipo'
    )
    explanation = models.TextField(
        blank=True,
        verbose_name='Explicação',
        help_text='Shown after answering'
    )
    points = models.PositiveIntegerField(default=1, verbose_name='Pontos')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')

    def __str__(self):
        return f'{self.question_text[:50]}...' if len(self.question_text) > 50 else self.question_text

    class Meta:
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'
        ordering = ['-created_at']
        # Legacy table name kept so the app split moves state, not data.
        db_table = 'courses_question'


class QuestionOption(models.Model):
    """Answer option for multiple choice questions."""

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
        verbose_name='Pergunta'
    )
    option_text = models.CharField(max_length=500, verbose_name='Opção')
    is_correct = models.BooleanField(default=False, verbose_name='Correta')
    order = models.PositiveIntegerField(default=0, verbose_name='Ordem')

    def __str__(self):
        return f'{self.option_text} {"✓" if self.is_correct else ""}'

    class Meta:
        verbose_name = 'Question Option'
        verbose_name_plural = 'Question Options'
        ordering = ['question', 'order']
        db_table = 'courses_questionoption'


class Quiz(models.Model):
    """Assessment activity for a module."""

    module = models.ForeignKey(
        'courses.Module',
        on_delete=models.CASCADE,
        related_name='quizzes',
        verbose_name='Módulo'
    )
    title = models.CharField(max_length=200, verbose_name='Título')
    description = models.TextField(blank=True, verbose_name='Descrição')
    passing_score = models.PositiveIntegerField(
        default=70,
        verbose_name='Nota de Aprovação (%)',
        help_text='Percentage required to pass'
    )
    max_attempts = models.PositiveIntegerField(
        default=3,
        verbose_name='Tentativas Máximas'
    )
    time_limit_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Tempo Limite (minutos)',
        help_text='Leave blank for no time limit'
    )
    order = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    is_published = models.BooleanField(default=False, verbose_name='Publicado')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')

    def __str__(self):
        return f'{self.module.title} - {self.title}'

    def total_points(self):
        """Calculate total points available in quiz."""
        return sum(qq.question.points for qq in self.quiz_questions.all())

    class Meta:
        verbose_name = 'Quiz'
        verbose_name_plural = 'Quizzes'
        ordering = ['module', 'order']
        unique_together = ['module', 'order']
        db_table = 'courses_quiz'


class QuizQuestion(models.Model):
    """Many-to-many through table linking quizzes and questions."""

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='quiz_questions',
        verbose_name='Quiz'
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='quiz_questions',
        verbose_name='Pergunta'
    )
    order = models.PositiveIntegerField(default=0, verbose_name='Ordem')

    def __str__(self):
        return f'{self.quiz.title} - Q{self.order}'

    class Meta:
        verbose_name = 'Quiz Question'
        verbose_name_plural = 'Quiz Questions'
        ordering = ['quiz', 'order']
        unique_together = ['quiz', 'question']
        db_table = 'courses_quizquestion'


class StudentProgress(models.Model):
    """Track student completion of lessons and quizzes."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='progress',
        verbose_name='Usuário'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='student_progress',
        verbose_name='Lição'
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='student_progress',
        verbose_name='Quiz'
    )
    completed = models.BooleanField(default=False, verbose_name='Concluído')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='Concluído em')
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Pontuação (%)',
        help_text='For quizzes only'
    )
    time_spent_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Tempo Gasto (segundos)'
    )

    def __str__(self):
        item = self.lesson or self.quiz
        return f'{self.user.email} - {item}'

    class Meta:
        verbose_name = 'Student Progress'
        verbose_name_plural = 'Student Progress'
        ordering = ['-completed_at']
        # Either lesson OR quiz must be set, not both
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(lesson__isnull=False, quiz__isnull=True) |
                    models.Q(lesson__isnull=True, quiz__isnull=False)
                ),
                name='lesson_or_quiz_not_both'
            )
        ]
        db_table = 'courses_studentprogress'


class QuizAttempt(models.Model):
    """Record of a student's quiz attempt."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts',
        verbose_name='Usuário'
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts',
        verbose_name='Quiz'
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Pontuação (%)'
    )
    passed = models.BooleanField(default=False, verbose_name='Aprovado')
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='Iniciado em')
    submitted_at = models.DateTimeField(null=True, blank=True, verbose_name='Enviado em')
    attempt_number = models.PositiveIntegerField(verbose_name='Tentativa Nº')

    def __str__(self):
        return f'{self.user.email} - {self.quiz.title} (Attempt {self.attempt_number})'

    class Meta:
        verbose_name = 'Quiz Attempt'
        verbose_name_plural = 'Quiz Attempts'
        ordering = ['-started_at']
        db_table = 'courses_quizattempt'


class StudentAnswer(models.Model):
    """Student's answer to a quiz question."""

    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='answers',
        verbose_name='Tentativa'
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='student_answers',
        verbose_name='Pergunta'
    )
    selected_option = models.ForeignKey(
        QuestionOption,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='student_answers',
        verbose_name='Opção Selecionada',
        help_text='For multiple choice questions'
    )
    text_answer = models.TextField(
        blank=True,
        verbose_name='Resposta em Texto',
        help_text='For short answer questions'
    )
    is_correct = models.BooleanField(default=False, verbose_name='Correta')
    points_earned = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name='Pontos Obtidos'
    )

    def __str__(self):
        return f'{self.attempt.user.email} - {self.question}'

    class Meta:
        verbose_name = 'Student Answer'
        verbose_name_plural = 'Student Answers'
        unique_together = ['attempt', 'question']
        db_table = 'courses_studentanswer'
