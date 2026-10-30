from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class HomeAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('homeuser', password='pass12345')

    def test_reportes_requiere_login(self):
        respuesta = self.client.get('/reportes/')
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/login/', respuesta.url)

    def test_delete_acta_get_no_permite(self):
        self.client.force_login(self.user)
        respuesta = self.client.get(reverse('delete_actconf', args=[1]))
        self.assertEqual(respuesta.status_code, 405)
