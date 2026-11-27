"""Tests for the Início (home) presence shortcuts and the professor PDF export.

Run with::

    python manage.py test --settings=ong_platform.settings_dev
"""

from django.urls import reverse

from core.permissions import MODULE_PERMISSIONS
from presence import views
from presence.models import PresenceRecord

from courses.tests_permissions import PermissionTestCase


class HomeWelcomeTests(PermissionTestCase):
    def test_home_is_a_welcome_not_a_catalogue(self):
        self.client.force_login(self.outsider)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('Bem-vindo(a) ao Indes Portal', html)
        # The old course carousels are gone.
        self.assertNotIn('Minhas aulas', html)
        self.assertNotIn('Presença pendente', html)
        self.assertNotIn('Suas chamadas', html)

    def test_aluno_sees_pending_checkin_with_quick_link(self):
        self.client.force_login(self.aluno)
        response = self.client.get(reverse('home'))
        html = response.content.decode()
        self.assertIn('Presença pendente', html)
        self.assertIn(
            reverse('presence_session_detail', args=[self.open_session.id]), html
        )
        # Closed sessions are not "pending".
        self.assertNotIn(
            reverse('presence_session_detail', args=[self.closed_session.id]), html
        )

    def test_aluno_already_checked_has_no_pending(self):
        PresenceRecord.objects.create(session=self.open_session, student=self.aluno)
        self.client.force_login(self.aluno)
        html = self.client.get(reverse('home')).content.decode()
        self.assertNotIn('Presença pendente', html)

    def test_aluno_home_does_not_leak_classmate_roster(self):
        self.client.force_login(self.aluno)
        html = self.client.get(reverse('home')).content.decode()
        self.assertNotIn(self.classmate.email, html)

    def test_professor_home_has_refresh_and_export(self):
        self.client.force_login(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('Suas chamadas', html)
        self.assertIn('data-presenca-refresh', html)
        self.assertIn(
            reverse('presence_session_summary', args=[self.open_session.id]), html
        )
        self.assertIn(
            reverse('presence_session_pdf', args=[self.open_session.id]), html
        )

    def test_professor_home_lists_present_students(self):
        PresenceRecord.objects.create(session=self.open_session, student=self.aluno)
        self.client.force_login(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn(self.aluno.email, html)

    def test_professor_does_not_see_other_professors_sessions(self):
        self.client.force_login(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertNotIn(
            reverse('presence_session_pdf', args=[self.other_session.id]), html
        )


class PresenceSummaryTests(PermissionTestCase):
    def test_professor_gets_json_snapshot(self):
        PresenceRecord.objects.create(session=self.open_session, student=self.aluno)
        self.client.force_login(self.professor)
        response = self.client.get(
            reverse('presence_session_summary', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data['present_count'], 1)
        self.assertEqual(data['total'], 2)
        self.assertEqual(data['absent_count'], 1)
        self.assertEqual(data['present'][0]['email'], self.aluno.email)
        self.assertTrue(data['is_open'])

    def test_aluno_cannot_read_summary(self):
        self.client.force_login(self.aluno)
        response = self.client.get(
            reverse('presence_session_summary', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_other_professor_cannot_read_summary(self):
        self.client.force_login(self.other_professor)
        response = self.client.get(
            reverse('presence_session_summary', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_outsider_without_module_gets_403(self):
        self.client.force_login(self.outsider)
        response = self.client.get(
            reverse('presence_session_summary', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_redirected(self):
        response = self.client.get(
            reverse('presence_session_summary', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 302)


class PresencePdfTests(PermissionTestCase):
    def test_professor_downloads_pdf_with_logo(self):
        PresenceRecord.objects.create(session=self.open_session, student=self.aluno)
        self.client.force_login(self.professor)
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('.pdf', response['Content-Disposition'])
        content = response.content
        self.assertTrue(content.startswith(b'%PDF'))
        # The Indes logo is embedded as an image XObject.
        self.assertIn(b'/Subtype /Image', content)

    def test_pdf_works_for_closed_session(self):
        self.client.force_login(self.professor)
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.closed_session.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_aluno_cannot_export(self):
        self.client.force_login(self.aluno)
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_other_professor_cannot_export(self):
        self.client.force_login(self.other_professor)
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_outsider_without_module_gets_403(self):
        self.client.force_login(self.outsider)
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_redirected(self):
        response = self.client.get(
            reverse('presence_session_pdf', args=[self.open_session.id])
        )
        self.assertEqual(response.status_code, 302)


class PresenceModuleConventionTests(PermissionTestCase):
    def test_new_views_follow_module_gating_convention(self):
        for view in (
            views.presence_session_summary_view,
            views.presence_session_pdf_view,
        ):
            with self.subTest(view=view.__name__):
                self.assertEqual(
                    view.module_permissions, (MODULE_PERMISSIONS['presenca'],)
                )
