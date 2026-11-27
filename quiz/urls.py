from django.urls import path
from . import views

urlpatterns = [
    path('quiz/<int:quiz_id>/', views.quiz_view, name='quiz_view'),
    path('quiz/<int:quiz_id>/take/', views.quiz_take_view, name='quiz_take'),
    path('quiz/result/<int:attempt_id>/', views.quiz_result_view, name='quiz_result'),
]
