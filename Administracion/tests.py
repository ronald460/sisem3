from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from Administracion.models import Departamento, Empleado


class AuthYFuncionariosTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('tester', password='pass12345')
        self.admin = User.objects.create_superuser('admin2', 'a@a.com', 'pass12345')
        self.area = Departamento.objects.create(name='Prueba')
        self.emp = Empleado.objects.create(
            document='V123',
            names='Juan Perez',
            address='Calle 1',
            birthday=date(1990, 1, 1),
            income=date(2020, 1, 1),
            phone='04121234567',
            sex='M',
            condition='act',
            position='Analista',
            area=self.area,
        )

    def test_home_requiere_login(self):
        respuesta = self.client.get('/home/')
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/login/', respuesta.url)

    def test_eliminar_get_no_borra(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(
            reverse('eliminar_funcionario', args=[self.emp.id])
        )
        self.assertEqual(respuesta.status_code, 405)
        self.assertTrue(Empleado.objects.filter(id=self.emp.id).exists())

    def test_editar_funcionario_actualiza(self):
        self.client.force_login(self.admin)
        self.client.post(
            reverse('editar_funcionario', args=[self.emp.id]),
            {
                'document': 'V123',
                'names': 'Juan Actualizado',
                'address': 'Calle 1',
                'birthday': '1990-01-01',
                'income': '2020-01-01',
                'phone': '04121234567',
                'sex': 'M',
                'condition': 'act',
                'position': 'Analista',
                'children': False,
                'area': self.area.id,
            },
        )
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.names, 'Juan Actualizado')
        self.assertEqual(Empleado.objects.filter(document='V123').count(), 1)
