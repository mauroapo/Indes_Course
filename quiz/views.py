from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Prefetch
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse

from core.permissions import MODULE_PERMISSIONS, module_required
from courses.models import Course, Module, Lesson
from .models import (
    Quiz, Question, QuestionOption, QuizQuestion,
    StudentProgress, QuizAttempt, StudentAnswer,
)
@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def quiz_view(request, quiz_id):
    """Display quiz and handle attempts."""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_published=True)
    course = quiz.module.course
    
    # Check enrollment
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'Você não está matriculado neste curso.')
        return redirect('my_courses')
    
    # Get previous attempts
    attempts = QuizAttempt.objects.filter(
        user=request.user,
        quiz=quiz
    ).order_by('-attempt_number')
    
    attempts_count = attempts.count()
    best_score = attempts.filter(passed=True).first()
    passed_attempt = attempts.filter(passed=True).count() > 0
    can_attempt = attempts_count < quiz.max_attempts and not passed_attempt
    
    # Get quiz questions
    quiz_questions = QuizQuestion.objects.filter(
        quiz=quiz
    ).select_related('question').prefetch_related(
        'question__options'
    ).order_by('order')
    
    return render(request, 'quiz/quiz.html', {
        'quiz': quiz,
        'course': course,
        'module': quiz.module,
        'quiz_questions': quiz_questions,
        'attempts': attempts[:5],  # Show last 5 attempts
        'attempts_count': attempts_count,
        'can_attempt': can_attempt,
        'best_score': best_score
    })


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def quiz_take_view(request, quiz_id):
    """Take a quiz attempt."""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_published=True)
    course = quiz.module.course
    
    # Check enrollment
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'Você não está matriculado neste curso.')
        return redirect('my_courses')
    
    # Check attempts remaining
    attempts_count = QuizAttempt.objects.filter(user=request.user, quiz=quiz).count()
    if attempts_count >= quiz.max_attempts:
        messages.error(request, 'Você atingiu o número máximo de tentativas.')
        return redirect('quiz_view', quiz_id=quiz.id)
    
    if request.method == 'POST':
        # Process quiz submission
        attempt = QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            attempt_number=attempts_count + 1,
            score=0,
            passed=False
        )
        
        total_points = 0
        earned_points = 0
        
        # Process each question
        quiz_questions = QuizQuestion.objects.filter(quiz=quiz).select_related('question')
        
        for qq in quiz_questions:
            question = qq.question
            total_points += question.points
            
            # Get student answer
            if question.question_type == 'MC':
                selected_option_id = request.POST.get(f'question_{question.id}')
                if selected_option_id:
                    selected_option = QuestionOption.objects.get(id=selected_option_id)
                    is_correct = selected_option.is_correct
                    points = question.points if is_correct else 0
                    earned_points += points
                    
                    StudentAnswer.objects.create(
                        attempt=attempt,
                        question=question,
                        selected_option=selected_option,
                        is_correct=is_correct,
                        points_earned=points
                    )
            
            elif question.question_type == 'TF':
                selected_option_id = request.POST.get(f'question_{question.id}')
                if selected_option_id:
                    selected_option = QuestionOption.objects.get(id=selected_option_id)
                    is_correct = selected_option.is_correct
                    points = question.points if is_correct else 0
                    earned_points += points
                    
                    StudentAnswer.objects.create(
                        attempt=attempt,
                        question=question,
                        selected_option=selected_option,
                        is_correct=is_correct,
                        points_earned=points
                    )
            
            elif question.question_type == 'SA':
                text_answer = request.POST.get(f'question_{question.id}', '').strip()
                # For now, mark as needs manual grading (is_correct=False)
                StudentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    text_answer=text_answer,
                    is_correct=False,
                    points_earned=0
                )
        
        # Calculate score percentage
        score_percentage = (earned_points / total_points * 100) if total_points > 0 else 0
        passed = score_percentage >= quiz.passing_score
        
        # Update attempt
        attempt.score = round(score_percentage, 2)
        attempt.passed = passed
        attempt.submitted_at = timezone.now()
        attempt.save()
        
        # Update student progress
        progress, created = StudentProgress.objects.get_or_create(
            user=request.user,
            quiz=quiz,
            defaults={'completed': False, 'score': 0}
        )
        
        if passed and (not progress.completed or score_percentage > progress.score):
            progress.completed = True
            progress.completed_at = timezone.now()
            progress.score = score_percentage
            progress.save()
        
        messages.success(request, f'Quiz enviado! Pontuação: {score_percentage:.1f}%')
        return redirect('quiz_result', attempt_id=attempt.id)
    
    # GET request - show quiz form
    quiz_questions = QuizQuestion.objects.filter(
        quiz=quiz
    ).select_related('question').prefetch_related(
        'question__options'
    ).order_by('order')
    
    return render(request, 'quiz/quiz_take.html', {
        'quiz': quiz,
        'course': course,
        'module': quiz.module,
        'quiz_questions': quiz_questions,
        'attempt_number': attempts_count + 1
    })


@login_required
@module_required(MODULE_PERMISSIONS['cursos'])
def quiz_result_view(request, attempt_id):
    """Display quiz results."""
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    
    # Get answers with questions
    answers = StudentAnswer.objects.filter(
        attempt=attempt
    ).select_related(
        'question',
        'selected_option'
    ).order_by('question__quiz_questions__order')
    
    return render(request, 'quiz/quiz_result.html', {
        'attempt': attempt,
        'quiz': attempt.quiz,
        'course': attempt.quiz.module.course,
        'answers': answers
    })
