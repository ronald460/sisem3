from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase

from Inmuebles.models import tasas_interes
from Inmuebles.views import (
    _anios_calculo,
    _calculo_periodo_euro_simple,
    _float_param,
    _valor_euro,
    calcular_intereses,
)


class CalculoInmueblesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('calcuser', password='pass12345')
        self.factory = RequestFactory()

    def test_add_calc_requiere_login(self):
        respuesta = self.client.get('/add_calcutations/')
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/login/', respuesta.url)

    def test_parametros_vacios_y_2026(self):
        request = self.factory.get('/', {'m_sect': '', 'm_typo_1': ''})
        self.assertEqual(_float_param(request, 'm_sect'), 0.0)
        resultado = _calculo_periodo_euro_simple(
            {
                'typo_1': None,
                'typo_2': None,
                'sector': None,
                'm_sector': 0,
                'm_typo_1': 0,
                'm_typo_2': 0,
            },
            2026,
        )
        self.assertIn('tax', resultado)
        self.assertIn(2026, _anios_calculo())

    def test_sin_tasa_intereses_cero(self):
        total = calcular_intereses(1000, date(2024, 1, 1), date(2024, 1, 10))
        self.assertEqual(total, Decimal('0'))

    def test_con_tasa_intereses(self):
        tasas_interes.objects.create(mes=1, ano=2024, value=Decimal('12'))
        total = calcular_intereses(1000, date(2024, 1, 1), date(2024, 1, 1))
        esperado = (Decimal('1000') * Decimal('12') / Decimal('100') / Decimal('360')) * 1
        self.assertEqual(total, esperado)

    def test_tasa_faltante_usa_ultima_guardada(self):
        tasas_interes.objects.create(mes=1, ano=2024, value=Decimal('12'))
        tasas_interes.objects.create(mes=2, ano=2024, value=Decimal('18'))
        # Mes 3/2024 no existe; debe usar la última tasa guardada (02/2024 = 18%)
        total = calcular_intereses(1000, date(2024, 3, 1), date(2024, 3, 10))
        esperado = (Decimal('1000') * Decimal('18') / Decimal('100') / Decimal('360')) * 10
        self.assertEqual(total, esperado)

    def test_euro_vacio_es_cero(self):
        self.assertEqual(_valor_euro(), 0.0)
