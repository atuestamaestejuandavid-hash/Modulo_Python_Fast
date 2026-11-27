from django.urls import path
from . import api, views

app_name = 'reportes'

urlpatterns = [
    path('', views.lista_reportes, name='lista'),
    path('nuevo/', views.crear_reporte, name='crear'),
    path('<int:pk>/editar/', views.editar_reporte, name='editar'),
    path('<int:pk>/eliminar/', views.eliminar_reporte, name='eliminar'),

    # API REST
    path('api/reportes/', api.ReporteListaApi.as_view(), name='api_lista'),
    path('api/reportes/<int:pk>/', api.ReporteDetalleApi.as_view(), name='api_detalle'),
    path('api/catalogos/', api.catalogos, name='api_catalogos'),
]