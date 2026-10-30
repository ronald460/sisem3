import io
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db.models import Q
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .models import Bienes_persona, otros_bienes_ci, otros_bienes_pd

COLOR_DEPOSITO = colors.HexColor('#5C0902')
COLORES_AREAS = {
    "Gerencia de Administración": colors.HexColor('#FF930F'),
    "Gerencia de Fiscalizacion": colors.HexColor('#EBE412'),
    "Gerencia de Publicidad": colors.HexColor('#01420D'),
    "División de Informática": colors.HexColor('#7D807D'),
    "Div. Calidad de Gest": colors.HexColor('#2B5EED'),
    "Gerencia de Licores": colors.HexColor('#FF0000'),
    "Gerencia General": colors.HexColor('#FFFFFF'),
    "Gerencia de Inmuebles": colors.HexColor('#FF00E5'),
    "Gerencia Juridica": colors.HexColor('#7F14A6'),
    "GADT": colors.HexColor('#06D6D6'),
    "Gerencia de Recaudación": colors.HexColor('#09FF00'),
    "Departamento de Apostilla": colors.HexColor('#55855C'),
    "Gerencia de Prensa": colors.HexColor('#6A7507'),
    "Deposito": COLOR_DEPOSITO,
    "Depósito": COLOR_DEPOSITO,
    "deposito": COLOR_DEPOSITO,
    "depósito": COLOR_DEPOSITO,
}


def _valor_bm(bien, bm_attr):
    return getattr(bien, bm_attr, None) or getattr(bien, 'bm_worker', '') or getattr(bien, 'bm', '')


def _texto_corto(texto, max_len=28):
    texto = str(texto or '')
    if len(texto) <= max_len:
        return texto
    return texto[: max_len - 3] + '...'


def _color_area(area_nombre):
    if area_nombre in COLORES_AREAS:
        return COLORES_AREAS[area_nombre]
    if area_nombre and area_nombre.lower().replace('ó', 'o') == 'deposito':
        return COLOR_DEPOSITO
    return colors.HexColor('#CCCCCC')


def _logo_etiquetas():
    logo_path = Path(settings.BASE_DIR) / 'static' / 'image' / 'semat_logo_bn.png'
    try:
        if logo_path.exists():
            return ImageReader(str(logo_path))
        return ImageReader('static/image/semat_logo_bn.png')
    except Exception:
        return None


def generar_pdf_etiquetas(bienes_queryset, area_nombre, bm_attr='bm'):
    color_area = _color_area(area_nombre)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    ancho_pagina, alto_pagina = A4
    margen_izquierdo = 1 * cm
    margen_superior = alto_pagina - 1.5 * cm
    margen_derecho = ancho_pagina - 1 * cm

    ancho_etiqueta = (margen_derecho - margen_izquierdo) / 3 - 0.3 * cm
    alto_etiqueta = 2.5 * cm
    separacion_horizontal = 0.3 * cm
    separacion_vertical = 0.4 * cm

    contador = 0
    pagina_actual = 1
    logo = _logo_etiquetas()
    bienes_list = list(bienes_queryset)

    def dibujar_etiqueta(canvas_p, x, y, bien, color_fondo, area_label):
        canvas_p.saveState()

        canvas_p.setFillColor(color_fondo)
        canvas_p.setStrokeColor(colors.black)
        canvas_p.setLineWidth(0.5)
        canvas_p.rect(x, y, ancho_etiqueta, alto_etiqueta, fill=1, stroke=1)

        brillo = (color_fondo.red * 0.299 + color_fondo.green * 0.587 + color_fondo.blue * 0.114)
        color_texto = colors.black if brillo > 0.7 else colors.white

        canvas_p.setFillColor(color_texto)
        canvas_p.setFont("Helvetica-Bold", 10)
        canvas_p.drawString(x + 4, y + alto_etiqueta - 10, _texto_corto(area_label.upper(), 22))

        canvas_p.setStrokeColor(color_texto)
        canvas_p.line(x + 5, y + alto_etiqueta - 15, x + ancho_etiqueta - 5, y + alto_etiqueta - 15)

        canvas_p.setFont("Helvetica-Bold", 8)
        canvas_p.drawString(x + 5, y + alto_etiqueta - 68, f"BM: {_valor_bm(bien, bm_attr)}")

        nombre_empleado = bien.id_worker.names if getattr(bien, 'id_worker', None) else "No asignado"
        canvas_p.drawString(x + 5, y + 47, _texto_corto(nombre_empleado))

        if logo:
            canvas_p.setFillAlpha(0.5)
            canvas_p.drawImage(logo, x + ancho_etiqueta - 160, y + 12, width=150, height=40, mask='auto')

        canvas_p.restoreState()

    for idx, bien in enumerate(bienes_list):
        columna = contador % 3
        fila = (contador // 3) % 6

        if columna == 0:
            x_actual = margen_izquierdo
        elif columna == 1:
            x_actual = margen_izquierdo + ancho_etiqueta + separacion_horizontal
        else:
            x_actual = margen_izquierdo + (ancho_etiqueta + separacion_horizontal) * 2

        y_actual = margen_superior - alto_etiqueta - (fila * (alto_etiqueta + separacion_vertical))

        dibujar_etiqueta(p, x_actual, y_actual, bien, color_area, area_nombre)

        contador += 1

        if contador % 18 == 0 and idx < len(bienes_list) - 1:
            p.setFont("Helvetica", 8)
            p.setFillColor(colors.grey)
            p.drawString(ancho_pagina - 50, 20, f"Página {pagina_actual}")
            pagina_actual += 1
            p.showPage()
            contador = 0
            p.setFillColor(color_area)

    p.setFont("Helvetica", 8)
    p.setFillColor(colors.grey)
    p.drawString(ancho_pagina - 50, 20, f"Página {pagina_actual}")

    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")
    p.setFont("Helvetica", 7)
    p.drawString(margen_izquierdo, 20, f"Generado: {fecha_actual} | Área: {area_nombre}")

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer, fecha_actual


def queryset_etiquetas_por_area_tipo(area, tipo):
    if tipo == 'bm':
        return (
            Bienes_persona.objects.filter(area=area)
            .filter(Q(estatus=True) | Q(estatus__isnull=True))
            .select_related('id_worker', 'area'),
            'bm_worker',
        )
    if tipo == 'ci':
        return otros_bienes_ci.objects.filter(area=area, status=True).select_related('id_worker', 'area'), 'bm'
    if tipo == 'pd':
        return otros_bienes_pd.objects.filter(area=area, status=True).select_related('id_worker', 'area'), 'bm'
    return None, None
