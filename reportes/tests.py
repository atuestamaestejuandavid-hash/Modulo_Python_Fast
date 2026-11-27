from datetime import date

from django.test import TestCase
from django.urls import reverse

from .forms import ReporteForm
from .models import Area, Reporte, Responsable, TipoReporte


class BaseDatos(TestCase):
    """Datos mínimos compartidos por las pruebas."""

    def setUp(self):
        self.area = Area.objects.create(nombre='Calidad')
        self.tipo_ra = TipoReporte.objects.create(nombre='Auditoría', prefijo='RA')
        self.tipo_rc = TipoReporte.objects.create(nombre='Calidad', prefijo='RC')
        self.resp = Responsable.objects.create(nombre='Ana', correo='ana@fast.co')

    def datos(self, **extra):
        d = {
            'tipo': self.tipo_ra.pk, 'area': self.area.pk,
            'responsable': self.resp.pk, 'periodo': 'Julio 2026',
            'fecha_inicio': '2026-07-01', 'fecha_fin': '2026-07-31',
            'estado': 'BORRADOR',
        }
        d.update(extra)
        return d

    def crear(self, tipo=None):
        return Reporte.objects.create(
            tipo=tipo or self.tipo_ra, area=self.area, periodo='Julio 2026',
            fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 31))


class ModeloTests(BaseDatos):
    def test_codigo_usa_prefijo_y_consecutivo(self):
        self.assertEqual(self.crear().codigo, 'RA-001')
        self.assertEqual(self.crear(self.tipo_rc).codigo, 'RC-002')

    def test_consecutivo_sigue_tras_eliminar_uno_intermedio(self):
        self.crear()
        r2 = self.crear()
        self.crear()
        r2.delete()
        self.assertEqual(self.crear().codigo, 'RA-004')

    def test_codigo_no_cambia_al_editar(self):
        r = self.crear()
        r.periodo = 'Agosto 2026'
        r.save()
        self.assertEqual(Reporte.objects.get(pk=r.pk).codigo, 'RA-001')


class FormularioTests(BaseDatos):
    def test_formulario_valido(self):
        self.assertTrue(ReporteForm(self.datos()).is_valid())

    def test_fecha_fin_anterior_es_invalida(self):
        form = ReporteForm(self.datos(fecha_fin='2026-06-01'))
        self.assertFalse(form.is_valid())

    def test_prefijo_invalido(self):
        t = TipoReporte(nombre='X', prefijo='r1')
        with self.assertRaises(Exception):
            t.full_clean()


class VistasTests(BaseDatos):
    def test_lista_responde(self):
        self.crear()
        r = self.client.get(reverse('reportes:lista'))
        self.assertContains(r, 'RA-001')

    def test_crear_reporte(self):
        r = self.client.post(reverse('reportes:crear'), self.datos())
        self.assertRedirects(r, reverse('reportes:lista'))
        self.assertEqual(Reporte.objects.count(), 1)

    def test_crear_invalido_no_guarda(self):
        self.client.post(reverse('reportes:crear'), self.datos(fecha_fin='2026-06-01'))
        self.assertEqual(Reporte.objects.count(), 0)

    def test_editar_reporte(self):
        rep = self.crear()
        self.client.post(reverse('reportes:editar', args=[rep.pk]),
                         self.datos(estado='APROBADO'))
        rep.refresh_from_db()
        self.assertEqual(rep.estado, 'APROBADO')

    def test_eliminar_solo_por_post(self):
        rep = self.crear()
        url = reverse('reportes:eliminar', args=[rep.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Reporte.objects.count(), 1)
        self.client.post(url)
        self.assertEqual(Reporte.objects.count(), 0)


class ApiTests(BaseDatos):
    """Pruebas de la API REST: verbos HTTP y códigos de estado."""

    def post_json(self, url, datos, metodo='post'):
        import json
        return getattr(self.client, metodo)(
            url, data=json.dumps(datos), content_type='application/json')

    def test_get_lista(self):
        self.crear()
        r = self.client.get(reverse('reportes:api_lista'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['count'], 1)

    def test_post_crea_con_201(self):
        r = self.post_json(reverse('reportes:api_lista'), self.datos())
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['codigo'], 'RA-001')

    def test_post_invalido_400(self):
        r = self.post_json(reverse('reportes:api_lista'),
                           self.datos(fecha_fin='2026-06-01'))
        self.assertEqual(r.status_code, 400)

    def test_post_json_malformado_400(self):
        r = self.client.post(reverse('reportes:api_lista'), data='{x',
                             content_type='application/json')
        self.assertEqual(r.status_code, 400)

    def test_post_campo_no_permitido_400(self):
        r = self.post_json(reverse('reportes:api_lista'),
                           self.datos(codigo='ZZ-999'))
        self.assertEqual(r.status_code, 400)

    def test_get_detalle_y_404(self):
        rep = self.crear()
        self.assertEqual(
            self.client.get(reverse('reportes:api_detalle', args=[rep.pk])).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('reportes:api_detalle', args=[9999])).status_code, 404)

    def test_put_reemplaza(self):
        rep = self.crear()
        r = self.post_json(reverse('reportes:api_detalle', args=[rep.pk]),
                           self.datos(estado='GENERADO'), metodo='put')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['estado'], 'GENERADO')

    def test_patch_parcial(self):
        rep = self.crear()
        r = self.post_json(reverse('reportes:api_detalle', args=[rep.pk]),
                           {'estado': 'APROBADO'}, metodo='patch')
        self.assertEqual(r.status_code, 200)
        rep.refresh_from_db()
        self.assertEqual(rep.estado, 'APROBADO')
        self.assertEqual(rep.periodo, 'Julio 2026')

    def test_delete_204(self):
        rep = self.crear()
        r = self.client.delete(reverse('reportes:api_detalle', args=[rep.pk]))
        self.assertEqual(r.status_code, 204)
        self.assertEqual(Reporte.objects.count(), 0)

    def test_catalogos(self):
        r = self.client.get(reverse('reportes:api_catalogos'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()['tipos']), 2)
