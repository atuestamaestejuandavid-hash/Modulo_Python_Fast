from django.contrib import admin

from .models import Area, Reporte, Responsable, TipoReporte


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'descripcion', 'activa')
    list_filter = ('activa',)
    search_fields = ('nombre',)


@admin.register(TipoReporte)
class TipoReporteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'prefijo')
    search_fields = ('nombre', 'prefijo')


@admin.register(Responsable)
class ResponsableAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cargo', 'correo', 'activo')
    list_filter = ('activo',)
    search_fields = ('nombre', 'correo')


@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'tipo', 'area', 'responsable', 'periodo', 'estado')
    list_filter = ('estado', 'tipo', 'area')
    search_fields = ('codigo', 'periodo')
    readonly_fields = ('codigo', 'fecha_creacion', 'fecha_actualizacion')
