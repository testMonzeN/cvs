from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import CompetitionsModel, SeminarModel
from cabinet.models import User


class CompetitionsModelTests(TestCase):
    def test_create_competition(self):
        competition = CompetitionsModel.objects.create(
            date=timezone.now() + timedelta(days=1), type='Снайпинг', description='Описание'
        )
        self.assertTrue(competition.status)

    def test_past_competition_is_closed(self):
        competition = CompetitionsModel.objects.create(
            date=timezone.now() - timedelta(days=1), type='Снайпинг', description='Описание'
        )
        self.assertFalse(competition.status)


class AccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', password='admin-pass-123', role_user='admin')
        self.user = User.objects.create_user(username='user', password='user-pass-123', role_user='user')

    def test_anonymous_redirected_from_create(self):
        response = self.client.get(reverse('competitions-create'))
        self.assertEqual(response.status_code, 302)

    def test_user_forbidden_from_create(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('competitions-create'))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_create(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('competitions-create'), {
            'date': (timezone.now() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M'),
            'type': 'Снайпинг',
            'description': 'Тест',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CompetitionsModel.objects.count(), 1)


class SeminarSignUpTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user', password='user-pass-123')
        self.seminar = SeminarModel.objects.create(date=timezone.now() + timedelta(days=1))
        self.url = reverse('seminar-sing-up', args=[self.seminar.pk])

    def test_anonymous_redirected_to_login(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        self.assertEqual(self.seminar.participants.count(), 0)

    def test_get_not_allowed(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_user_signs_up(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse('seminar_detail', args=[self.seminar.pk]))
        self.assertTrue(self.seminar.participants.filter(pk=self.user.pk).exists())

    def test_closed_seminar_rejects(self):
        self.seminar.status = False
        self.seminar.save()
        self.client.force_login(self.user)
        self.client.post(self.url)
        self.assertEqual(self.seminar.participants.count(), 0)

    def test_external_next_ignored(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, {'next': 'https://evil.example/'})
        self.assertRedirects(response, reverse('seminar_detail', args=[self.seminar.pk]))

    def test_seminar_pages_render(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('seminar')), self.url)
        self.assertContains(self.client.get(reverse('seminar_detail', args=[self.seminar.pk])), self.url)


class AboutPageTests(TestCase):
    def test_about_page(self):
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'О клубе')
        self.assertContains(response, 'Снайпинг МК')
