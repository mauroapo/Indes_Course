from django.shortcuts import render
from django.http import FileResponse, Http404, JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.staticfiles import finders
from django.views.decorators.csrf import requires_csrf_token
from presence.models import Turma
from presence.permissions import ALUNO, PROFESSOR, presence_role


@login_required
def home_view(request):
    """Início: a pt-BR welcome plus presence shortcuts.

    Alunos see the open sessions they still need to confirm; professors see the
    sessions they opened, with a live attendance list, a refresh button and a
    PDF export. No course carousels: the page is a welcome, not a catalogue.
    """
    user = request.user

    # Aluno: open sessions in their turmas that they have not confirmed yet.
    pending_checkins = []
    for turma in Turma.objects.filter(students=user, is_active=True):
        if presence_role(user, turma) != ALUNO:
            continue
        for session in turma.presence_sessions.filter(is_open=True):
            if not session.records.filter(student=user).exists():
                pending_checkins.append({'session': session, 'turma': turma})
    pending_checkins.sort(key=lambda item: item['session'].date, reverse=True)

    # Professor: sessions they opened, newest first, with the current roster.
    if user.is_superuser or user.is_staff:
        teaching = Turma.objects.filter(is_active=True)
    else:
        teaching = Turma.objects.filter(professor=user, is_active=True)
    professor_sessions = []
    for turma in teaching:
        if presence_role(user, turma) != PROFESSOR:
            continue
        for session in turma.presence_sessions.order_by('-date', '-created_at')[:5]:
            present = [record.student for record in session.records.select_related('student')]
            present.sort(key=lambda s: (s.get_full_name() or s.email).lower())
            total = turma.students.count()
            professor_sessions.append({
                'session': session,
                'turma': turma,
                'present_students': present,
                'present_count': len(present),
                'absent_count': max(total - len(present), 0),
                'total': total,
            })

    return render(request, 'core/home.html', {
        'pending_checkins': pending_checkins,
        'professor_sessions': professor_sessions,
    })


@requires_csrf_token
def error_403(request, exception=None):
    """Branded 403 page — reached from ``PermissionDenied`` (see handler403)."""
    return render(
        request,
        '403.html',
        {'exception': exception},
        status=403,
    )


def favicon_view(request):
    """Serve the PNG favicon at /favicon.ico.

    Browsers request /favicon.ico directly. Without this view
    ``AuthRequiredMiddleware`` answered it with a 302 to the login page, which
    wasted a full HTML render on every page load. Returning the (offline) PNG
    keeps the request cheap and gives the tab a real icon.
    """
    path = finders.find('core/img/favicon-192x192.png')
    if not path:
        raise Http404('favicon not found')
    return FileResponse(open(path, 'rb'), content_type='image/png')


def healthcheck(request):
    """Simple healthcheck endpoint."""
    return JsonResponse({'status': 'healthy'})