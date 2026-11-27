from django.urls import path
from . import views

urlpatterns = [
    path('turmas/', views.turma_list_view, name='turma_list'),
    path('turmas/<int:turma_id>/', views.turma_detail_view, name='turma_detail'),
    path('turmas/<int:turma_id>/session/create/', views.presence_session_create_view, name='presence_session_create'),
    path('turmas/session/<int:session_id>/', views.presence_session_detail_view, name='presence_session_detail'),
    path('turmas/session/<int:session_id>/toggle/', views.presence_session_toggle_view, name='presence_session_toggle'),
    path('turmas/session/<int:session_id>/checkin/', views.presence_checkin_view, name='presence_checkin'),
    path('turmas/session/<int:session_id>/remove/<int:student_id>/', views.presence_remove_view, name='presence_remove'),
    path('turmas/session/<int:session_id>/summary/', views.presence_session_summary_view, name='presence_session_summary'),
    path('turmas/session/<int:session_id>/pdf/', views.presence_session_pdf_view, name='presence_session_pdf'),
]
