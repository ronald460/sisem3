import io
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db.models import Q
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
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


def _datos_bien_qr(bien, bm_attr, tipo_label):
    bm = _valor_bm(bien, bm_attr) or "S/N"
    descripcion = getattr(bien, 'description', '') or "Sin descripción"
    serial = getattr(bien, 'serial', '') or "S/S"
    area = bien.area.name if getattr(bien, 'area', None) else "Sin área"
    responsable = bien.id_worker.names if getattr(bien, 'id_worker', None) else "No asignado"
    condicion = getattr(bien, 'condition', '') or "N/A"
    return {
        'bm': str(bm),
        'descripcion': str(descripcion).strip(),
        'serial': str(serial),
        'area': str(area),
        'responsable': str(responsable),
        'condicion': str(condicion),
        'tipo': tipo_label,
    }


def _contenido_qr(datos):
    lineas = [
        f"TIPO: {datos['tipo']}",
        f"BM: {datos['bm']}",
        f"DESCRIPCION: {datos['descripcion']}",
        f"SERIAL: {datos['serial']}",
        f"AREA: {datos['area']}",
        f"RESPONSABLE: {datos['responsable']}",
        f"CONDICION: {datos['condicion']}",
    ]
    return '\n'.join(lineas)


def generar_pdf_etiquetas_qr(bienes_queryset, area_nombre, bm_attr='bm', tipo_label='Bienes'):
    """Genera etiquetas con código QR escaneable e información del bien.

    Distribución: 2 columnas x 3 filas (6 etiquetas por página A4),
    cada una con el QR (con la información del bien embebida) y los datos en texto.
    """
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    ancho_pagina, alto_pagina = A4
    margen_izq = 1.2 * cm
    margen_sup = alto_pagina - 1.5 * cm

    ancho_etiqueta = (ancho_pagina - 2 * margen_izq - 0.8 * cm) / 2
    alto_etiqueta = 6.2 * cm
    sep_h = 0.8 * cm
    sep_v = 0.6 * cm

    qr_lado = 3.4 * cm

    bienes_list = list(bienes_queryset)
    logo = _logo_etiquetas()
    contador = 0
    pagina_actual = 1

    def dibujar_etiqueta_qr(canvas_p, x, y, datos):
        canvas_p.saveState()

        canvas_p.setFillColor(colors.white)
        canvas_p.setStrokeColor(colors.HexColor('#1A3C6E'))
        canvas_p.setLineWidth(1.2)
        canvas_p.rect(x, y, ancho_etiqueta, alto_etiqueta, fill=1, stroke=1)

        # Encabezado con color del área
        canvas_p.setFillColor(colors.HexColor('#1A3C6E'))
        canvas_p.rect(x, y + alto_etiqueta - 0.7 * cm, ancho_etiqueta, 0.7 * cm, fill=1, stroke=0)
        canvas_p.setFillColor(colors.white)
        canvas_p.setFont("Helvetica-Bold", 9)
        canvas_p.drawString(x + 6, y + alto_etiqueta - 0.45 * cm, _texto_corto(f"{area_nombre} - {datos['tipo']}", 38).upper())

        # Código QR
        contenido = _contenido_qr(datos)
        qr = QrCodeWidget(contenido)
        bounds = qr.getBounds()
        w = bounds[2] - bounds[0]
        h = bounds[3] - bounds[1]
        d = Drawing(qr_lado, qr_lado, transform=[qr_lado / w, 0, 0, qr_lado / h, 0, 0])
        d.add(qr)
        renderPDF.draw(d, canvas_p, x + 6, y + 0.35 * cm)

        # Texto descriptivo al lado del QR
        texto_x = x + 6 + qr_lado + 0.3 * cm
        texto_y = y + alto_etiqueta - 1.25 * cm
        max_chars = 24

        canvas_p.setFillColor(colors.black)
        canvas_p.setFont("Helvetica-Bold", 10)
        canvas_p.drawString(texto_x, texto_y, f"BM: {_texto_corto(datos['bm'], max_chars)}")

        canvas_p.setFont("Helvetica", 8)
        texto_y -= 12
        desc = datos['descripcion']
        lineas_desc = [desc[i:i + max_chars] for i in range(0, min(len(desc), max_chars * 3), max_chars)]
        for linea in lineas_desc:
            canvas_p.drawString(texto_x, texto_y, linea)
            texto_y -= 9
        if len(desc) > max_chars * 3:
            texto_y += 9
            canvas_p.drawString(texto_x, texto_y - 9 * (len(lineas_desc) - 1) - 9, "...")

        texto_y -= 4
        for etiqueta, valor in (
            ('Serial', datos['serial']),
            ('Responsable', datos['responsable']),
            ('Condición', datos['condicion']),
        ):
            canvas_p.setFont("Helvetica-Bold", 7.5)
            canvas_p.drawString(texto_x, texto_y, f"{etiqueta}:")
            canvas_p.setFont("Helvetica", 7.5)
            canvas_p.drawString(texto_x + 52, texto_y, _texto_corto(str(valor), 18))
            texto_y -= 10

        if logo:
            canvas_p.saveState()
            canvas_p.setFillAlpha(0.35)
            canvas_p.drawImage(logo, x + 10, y + alto_etiqueta - 1.5 * cm, width=90, height=26, mask='auto')
            canvas_p.restoreState()

        canvas_p.restoreState()

    for idx, bien in enumerate(bienes_list):
        datos = _datos_bien_qr(bien, bm_attr, tipo_label)
        columna = contador % 2
        fila = (contador // 2) % 3

        x_actual = margen_izq + columna * (ancho_etiqueta + sep_h)
        y_actual = margen_sup - alto_etiqueta - fila * (alto_etiqueta + sep_v)

        dibujar_etiqueta_qr(p, x_actual, y_actual, datos)

        contador += 1

        if contador % 6 == 0 and idx < len(bienes_list) - 1:
            p.setFont("Helvetica", 8)
            p.setFillColor(colors.grey)
            p.drawString(ancho_pagina - 60, 20, f"Página {pagina_actual}")
            pagina_actual += 1
            p.showPage()

    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")
    p.setFont("Helvetica", 7)
    p.setFillColor(colors.grey)
    p.drawString(ancho_pagina - 60, 20, f"Página {pagina_actual}")
    p.drawString(margen_izq, 20, f"Generado: {fecha_actual} | Área: {area_nombre} | Etiquetas con QR")

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer, fecha_actual
