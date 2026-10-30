from Administracion.models import Empleado
from .models import encargado_bienes


def es_admin_bienes(user):
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or user.is_staff


def get_empleados_por_area_usuario(usuario):
    """Retorna queryset de empleados según el tipo de usuario"""
    if es_admin_bienes(usuario):
        return Empleado.objects.all()

    responsable = encargado_bienes.objects.filter(id_worker=usuario, status=True).first()
    if responsable:
        return Empleado.objects.filter(area=responsable.area)

    return Empleado.objects.none()

def get_user_role(user):

    if not user or not user.is_authenticated:
        return 'empleado_normal'

    if es_admin_bienes(user):
        return 'admin'

    encargado = encargado_bienes.objects.filter(id_worker=user, status=True).first()
    if encargado:
        return ('encargado_bienes', encargado.area)

    return 'empleado_normal'