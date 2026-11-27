from django.db import models
from django.conf import settings


class Course(models.Model):
    """Course model."""
    
    name = models.CharField(max_length=200, verbose_name='Nome')
    description = models.TextField(blank=True, verbose_name='Descrição')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Preço')
    image_url = models.URLField(max_length=500, verbose_name='URL da Imagem')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    is_active = models.BooleanField(default=True, verbose_name='Ativo')
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['-created_at']
        permissions = [
            ('access_courses', 'Pode acessar o módulo Cursos'),
        ]


class Enrollment(models.Model):
    """User course enrollment."""
    
    SOURCE_CHOICES = [
        ('individual', 'Individual'),
        ('org_package', 'Organization Package'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    acquired_at = models.DateTimeField(auto_now_add=True, verbose_name='Adquirido em')
    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default='individual',
        verbose_name='Origem'
    )
    
    def __str__(self):
        return f'{self.user.email} - {self.course.name}'
    
    class Meta:
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'
        unique_together = ['user', 'course']
        ordering = ['-acquired_at']


# ============================================================================
# COURSE CONTENT MANAGEMENT MODELS
# ============================================================================

class Module(models.Model):
    """Course module/section grouping related content."""
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='modules',
        verbose_name='Curso'
    )
    title = models.CharField(max_length=200, verbose_name='Título')
    description = models.TextField(blank=True, verbose_name='Descrição')
    order = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    is_published = models.BooleanField(default=False, verbose_name='Publicado')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')
    
    def __str__(self):
        return f'{self.course.name} - {self.title}'
    
    class Meta:
        verbose_name = 'Module'
        verbose_name_plural = 'Modules'
        ordering = ['course', 'order']
        unique_together = ['course', 'order']


class Lesson(models.Model):
    """Individual lesson with rich content."""
    
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name='lessons',
        verbose_name='Módulo'
    )
    title = models.CharField(max_length=200, verbose_name='Título')
    content = models.TextField(verbose_name='Conteúdo', help_text='Rich text content (HTML supported)')
    video_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name='URL do Vídeo',
        help_text='YouTube or Vimeo URL'
    )
    duration_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Duração (minutos)',
        help_text='Estimated time to complete'
    )
    order = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    is_published = models.BooleanField(default=False, verbose_name='Publicado')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')
    
    @property
    def embed_video_url(self):
        """Returns the appropriate embed URL for the video (e.g., converting Drive view links to preview)."""
        if not self.video_url:
            return ""
            
        url = self.video_url
        if 'drive.google.com' in url and '/view' in url:
            view_idx = url.find('/view')
            if view_idx != -1:
                return url[:view_idx] + '/preview'
        return url

    def __str__(self):
        return f'{self.module.title} - {self.title}'
    
    class Meta:
        verbose_name = 'Lesson'
        verbose_name_plural = 'Lessons'
        ordering = ['module', 'order']
        unique_together = ['module', 'order']
