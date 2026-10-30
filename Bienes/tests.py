from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class BienesAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('bienesuser', password='pass12345')

    def test_bienes_requiere_login(self):
        respuesta = self.client.get('/bienes/')
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/login/', respuesta.url)

    def test_delete_pd_get_no_permite(self):
        self.client.force_login(self.user)
        respuesta = self.client.get(reverse('delete_bien_pd', args=[1]))
        self.assertEqual(respuesta.status_code, 405)

    def test_delete_ci_get_no_permite(self):
        self.client.force_login(self.user)
        respuesta = self.client.get(reverse('delete_bien_ci', args=[1]))
        self.assertEqual(respuesta.status_code, 405)
