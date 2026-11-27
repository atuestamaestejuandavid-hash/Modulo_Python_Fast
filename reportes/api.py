"""API REST del módulo de reportes (sin dependencias externas).

Endpoints (prefijo /reportes/):
    GET    api/reportes/          -> lista paginada (filtros: estado, tipo, area)
    POST   api/reportes/          -> crea un reporte            (201)
    GET    api/reportes/<id>/     -> consulta un reporte        (200 / 404)
    PUT    api/reportes/<id>/     -> actualización completa     (200 / 400 / 404)
    PATCH  api/reportes/<id>/     -> actualización parcial      (200 / 400 / 404)
    DELETE api/reportes/<id>/     -> elimina un reporte         (204 / 404)
    GET    api/catalogos/         -> áreas, tipos y responsables (ids para crear)

Se reutiliza ReporteForm para validar, así web y API comparten reglas de negocio.
"""
import json

from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from .forms import ReporteForm
from .models import Area, Reporte, Responsable, TipoReporte

CAMPOS_EDITABLES = {
    'tipo', 'area', 'responsable', 'periodo',
    'fecha_inicio', 'fecha_fin', 'estado',
}
PAGE_SIZE_MAX = 50


def serializar(reporte):
    """Convierte un Reporte en un diccionario listo para JSON."""
    return {
        'id': reporte.pk,
        'codigo': reporte.codigo,
        'tipo': {'id': reporte.tipo_id, 'nombre': reporte.tipo.nombre},
        'area': {'id': reporte.area_id, 'nombre': reporte.area.nombre},
        'responsable': (
            {'id': reporte.responsable_id, 'nombre': reporte.responsable.nombre}
            if reporte.responsable_id else None
        ),
        'periodo': reporte.periodo,
        'fecha_inicio': reporte.fecha_inicio.isoformat(),
        'fecha_fin': reporte.fecha_fin.isoformat(),
        'estado': reporte.estado,
        'fecha_creacion': reporte.fecha_creacion.isoformat(),
        'fecha_actualizacion': reporte.fecha_actualizacion.isoformat(),
    }


def error(mensaje, status, detalle=None):
    cuerpo = {'error': mensaje}
    if detalle:
        cuerpo['detalle'] = detalle
    return JsonResponse(cuerpo, status=status, json_dumps_params={'ensure_ascii': False})


def leer_json(request):
    """Devuelve el cuerpo como dict o lanza ValueError si no es válido."""
    try:
        datos = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('El cuerpo de la petición no es un JSON válido.')
    if not isinstance(datos, dict):
        raise ValueError('El cuerpo debe ser un objeto JSON.')
    desconocidos = set(datos) - CAMPOS_EDITABLES
    if desconocidos:
        raise ValueError(
            'Campos no permitidos: ' + ', '.join(sorted(desconocidos)) + '.'
        )
    return datos


def errores_formulario(form):
    return {
        campo: [e['message'] for e in lista]
        for campo, lista in form.errors.get_json_data().items()
    }


def datos_actuales(reporte):
    """Valores actuales del reporte en el formato que espera el formulario."""
    return {
        'tipo': reporte.tipo_id,
        'area': reporte.area_id,
        'responsable': reporte.responsable_id,
        'periodo': reporte.periodo,
        'fecha_inicio': reporte.fecha_inicio.isoformat(),
        'fecha_fin': reporte.fecha_fin.isoformat(),
        'estado': reporte.estado,
    }


@method_decorator(csrf_exempt, name='dispatch')
class ReporteListaApi(View):
    """GET lista / POST crea."""

    def get(self, request):
        qs = Reporte.objects.select_related('tipo', 'area', 'responsable')
        for filtro in ('estado', 'tipo', 'area'):
            valor = request.GET.get(filtro)
            if valor:
                clave = 'estado' if filtro == 'estado' else f'{filtro}_id'
                try:
                    qs = qs.filter(**{clave: valor})
                except (ValueError, TypeError):
                    return error(f'Valor inválido para el filtro "{filtro}".', 400)

        try:
            tam = min(int(request.GET.get('page_size', 10)), PAGE_SIZE_MAX)
            tam = max(tam, 1)
        except ValueError:
            return error('page_size debe ser un número entero.', 400)

        pagina = Paginator(qs, tam).get_page(request.GET.get('page'))
        return JsonResponse({
            'count': pagina.paginator.count,
            'page': pagina.number,
            'num_pages': pagina.paginator.num_pages,
            'results': [serializar(r) for r in pagina],
        }, json_dumps_params={'ensure_ascii': False})

    def post(self, request):
        try:
            datos = leer_json(request)
        except ValueError as exc:
            return error(str(exc), 400)

        form = ReporteForm(datos)
        if not form.is_valid():
            return error('Datos inválidos.', 400, errores_formulario(form))

        reporte = form.save()
        respuesta = JsonResponse(
            serializar(reporte), status=201,
            json_dumps_params={'ensure_ascii': False},
        )
        respuesta['Location'] = f'/reportes/api/reportes/{reporte.pk}/'
        return respuesta


@method_decorator(csrf_exempt, name='dispatch')
class ReporteDetalleApi(View):
    """GET consulta / PUT reemplaza / PATCH modifica / DELETE elimina."""

    def get(self, request, pk):
        reporte = get_object_or_404(
            Reporte.objects.select_related('tipo', 'area', 'responsable'), pk=pk)
        return JsonResponse(serializar(reporte),
                            json_dumps_params={'ensure_ascii': False})

    def _actualizar(self, request, pk, parcial):
        reporte = get_object_or_404(Reporte, pk=pk)
        try:
            datos = leer_json(request)
        except ValueError as exc:
            return error(str(exc), 400)

        if parcial:
            combinados = datos_actuales(reporte)
            combinados.update(datos)
            datos = combinados

        form = ReporteForm(datos, instance=reporte)
        if not form.is_valid():
            return error('Datos inválidos.', 400, errores_formulario(form))

        reporte = form.save()
        return JsonResponse(serializar(reporte),
                            json_dumps_params={'ensure_ascii': False})

    def put(self, request, pk):
        return self._actualizar(request, pk, parcial=False)

    def patch(self, request, pk):
        return self._actualizar(request, pk, parcial=True)

    def delete(self, request, pk):
        get_object_or_404(Reporte, pk=pk).delete()
        return HttpResponse(status=204)


def catalogos(request):
    """GET: ids de áreas, tipos y responsables para armar peticiones POST/PUT."""
    return JsonResponse({
        'areas': list(Area.objects.filter(activa=True).values('id', 'nombre')),
        'tipos': list(TipoReporte.objects.values('id', 'nombre', 'prefijo')),
        'responsables': list(
            Responsable.objects.filter(activo=True).values('id', 'nombre')),
        'estados': [valor for valor, _ in Reporte.Estado.choices],
    }, json_dumps_params={'ensure_ascii': False})
