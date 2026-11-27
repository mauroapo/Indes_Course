from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Prefetch
from django.core.signing import Signer
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse

from core.permissions import MODULE_PERMISSIONS, module_required
from quiz.models import Quiz, StudentProgress
from .models import Course, Enrollment, Module, Lesson


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def my_courses_view(request):
    """Display user's enrolled courses."""
    search_query = request.GET.get('search', '')
    
    # Get user's enrolled courses
    enrollments = Enrollment.objects.filter(user=request.user).select_related('course')
    courses = [enrollment.course for enrollment in enrollments]
    
    # Apply search filter
    if search_query:
        courses = [c for c in courses if search_query.lower() in c.name.lower()]
    
    return render(request, 'courses/my_courses.html', {
        'courses': courses,
        'search_query': search_query
    })


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def acquire_courses_view(request):
    """Display available courses for purchase."""
    search_query = request.GET.get('search', '')
    sort_by = request.GET.get('sort', '')
    
    # Get user's enrolled course IDs
    enrolled_course_ids = Enrollment.objects.filter(
        user=request.user
    ).values_list('course_id', flat=True)
    
    # Get available courses (active and not enrolled)
    courses = Course.objects.filter(is_active=True).exclude(id__in=enrolled_course_ids)
    
    # Apply search filter
    if search_query:
        courses = courses.filter(name__icontains=search_query)
    
    # Apply sorting
    if sort_by == 'price_asc':
        courses = courses.order_by('price')
    elif sort_by == 'price_desc':
        courses = courses.order_by('-price')
    else:
        courses = courses.order_by('-created_at')
    
    return render(request, 'courses/acquire_courses.html', {
        'courses': courses,
        'search_query': search_query,
        'sort_by': sort_by
    })


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def course_redirect_view(request, course_id):
    """Redirect to internal course player."""
    course = get_object_or_404(Course, id=course_id)
    
    # Check if user is enrolled
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'Você precisa estar matriculado neste curso.')
        return redirect('acquire_courses')
    
    # Redirect to course detail view
    return redirect('course_detail', course_id=course.id)


# ============================================================================
# COURSE CONTENT VIEWS
# ============================================================================

@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def course_detail_view(request, course_id):
    """Display course structure with modules and progress."""
    course = get_object_or_404(Course, id=course_id)
    
    # Check enrollment
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'Você não está matriculado neste curso.')
        return redirect('acquire_courses')
    
    # Get modules with lessons and quizzes
    modules = Module.objects.filter(
        course=course,
        is_published=True
    ).prefetch_related(
        Prefetch('lessons', queryset=Lesson.objects.filter(is_published=True).order_by('order')),
        Prefetch('quizzes', queryset=Quiz.objects.filter(is_published=True).order_by('order'))
    ).order_by('order')
    
    # Get user progress
    lesson_progress = StudentProgress.objects.filter(
        user=request.user,
        lesson__module__course=course,
        completed=True
    ).values_list('lesson_id', flat=True)
    
    quiz_progress = StudentProgress.objects.filter(
        user=request.user,
        quiz__module__course=course,
        completed=True
    ).values_list('quiz_id', flat=True)
    
    # Calculate overall progress
    total_items = sum(m.lessons.count() + m.quizzes.count() for m in modules)
    completed_items = len(lesson_progress) + len(quiz_progress)
    progress_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
    
    return render(request, 'courses/course_detail.html', {
        'course': course,
        'modules': modules,
        'lesson_progress': list(lesson_progress),
        'quiz_progress': list(quiz_progress),
        'progress_percentage': round(progress_percentage, 1),
        'completed_items': completed_items,
        'total_items': total_items
    })


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def lesson_view(request, lesson_id):
    """Display lesson content."""
    lesson = get_object_or_404(Lesson, id=lesson_id, is_published=True)
    course = lesson.module.course
    
    # Check enrollment
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'Você não está matriculado neste curso.')
        return redirect('my_courses')
    
    # Get or create progress
    progress, created = StudentProgress.objects.get_or_create(
        user=request.user,
        lesson=lesson,
        defaults={'completed': False}
    )
    
    # Mark as complete if requested
    if request.method == 'POST' and request.POST.get('action') == 'complete':
        if not progress.completed:
            progress.completed = True
            progress.completed_at = timezone.now()
            progress.save()
            messages.success(request, 'Lição concluída!')
        return redirect('lesson_view', lesson_id=lesson.id)
    
    # Get navigation (previous/next lessons in module)
    module_lessons = list(lesson.module.lessons.filter(is_published=True).order_by('order'))
    current_index = module_lessons.index(lesson)
    previous_lesson = module_lessons[current_index - 1] if current_index > 0 else None
    next_lesson = module_lessons[current_index + 1] if current_index < len(module_lessons) - 1 else None
    
    return render(request, 'courses/lesson.html', {
        'lesson': lesson,
        'course': course,
        'module': lesson.module,
        'progress': progress,
        'previous_lesson': previous_lesson,
        'next_lesson': next_lesson
    })
