# FAST – Módulo de Reportes (Django + API REST)

Proyecto SENA ADSO · GA7-220501096-AA3-EV01

## Instalación
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
# Crear la base de datos en MySQL:  CREATE DATABASE fast_calidad CHARACTER SET utf8mb4;
# Opcional: variables DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Cargar primero Áreas, Tipos de reporte (prefijo de 2 letras mayúsculas) y Responsables en
`http://127.0.0.1:8000/admin/`. Pruebas: `python manage.py test reportes`.

## Interfaz web
`http://127.0.0.1:8000/reportes/` (listar, crear, editar y eliminar).

## API REST (JSON)
| Verbo | Ruta | Acción | Códigos |
|---|---|---|---|
| GET | `/reportes/api/reportes/` | Lista paginada. Filtros: `estado`, `tipo`, `area`, `page`, `page_size` | 200, 400 |
| POST | `/reportes/api/reportes/` | Crea un reporte | 201, 400 |
| GET | `/reportes/api/reportes/<id>/` | Consulta uno | 200, 404 |
| PUT | `/reportes/api/reportes/<id>/` | Reemplaza (todos los campos) | 200, 400, 404 |
| PATCH | `/reportes/api/reportes/<id>/` | Modifica campos sueltos | 200, 400, 404 |
| DELETE | `/reportes/api/reportes/<id>/` | Elimina | 204, 404 |
| GET | `/reportes/api/catalogos/` | Ids de áreas, tipos, responsables y estados | 200 |

Campos de entrada: `tipo`, `area`, `responsable` (ids; responsable es opcional), `periodo`,
`fecha_inicio`, `fecha_fin` (AAAA-MM-DD) y `estado` (BORRADOR, GENERADO, APROBADO, ARCHIVADO).
El `codigo` (RA-001…) lo genera el sistema y no se puede enviar.

### Ejemplos (Postman o curl)
```bash
curl -X POST http://127.0.0.1:8000/reportes/api/reportes/ \
  -H "Content-Type: application/json" \
  -d '{"tipo":1,"area":1,"responsable":1,"periodo":"Julio 2026",
       "fecha_inicio":"2026-07-01","fecha_fin":"2026-07-31","estado":"BORRADOR"}'

curl -X PATCH http://127.0.0.1:8000/reportes/api/reportes/1/ \
  -H "Content-Type: application/json" -d '{"estado":"APROBADO"}'

curl -X DELETE http://127.0.0.1:8000/reportes/api/reportes/1/
```
Error de validación (400):
```json
{"error": "Datos inválidos.", "detalle": {"__all__": ["La fecha de fin no puede ser anterior a la fecha de inicio."]}}
```

## Nota de seguridad
La API está exenta de CSRF y sin autenticación para poder probarla con Postman. Antes de
publicarla se debe agregar autenticación (por ejemplo tokens con Django REST Framework).
