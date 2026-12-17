# Sistema Web de Gestión de Solicitudes de Mantenimiento y Soporte Técnico (Centro Minero)

Aplicación web hecha con **Django** para registrar, asignar y hacer seguimiento a reportes de fallas y soporte técnico en el Centro Minero. Proyecto del caso práctico (requisito para habilitar la evaluación final).

## Funcionalidades

- **Autenticación**: inicio y cierre de sesión; todas las vistas están protegidas con login.
- **Panel resumen**: conteo de tickets por estado (Abierto, En Proceso, Resuelto, Cerrado), total y últimos tickets.
- **CRUD de tickets**: crear, listar, consultar, actualizar y eliminar, con **filtros por estado y prioridad** y botones para cambiar el estado.
- **CRUD de catálogos**: categorías de falla, técnicos y solicitantes.
- **Reglas de negocio** (en el modelo y en los formularios):
  - No se puede poner un ticket En Proceso, Resuelto o Cerrado sin técnico asignado.
  - No se puede resolver ni cerrar sin diagnóstico de solución.
  - Un ticket cerrado debe tener fecha de cierre, y esta no puede ser anterior a la de creación.
  - Solo un ticket cerrado puede tener fecha de cierre.
  - No se puede asignar un técnico inactivo.
  - El título (mínimo 5 caracteres) y la descripción son obligatorios.

## Arquitectura MVT

| Capa | Archivo | Qué hace |
|------|---------|----------|
| Modelo | `tickets/models.py` | Entidades, relaciones y reglas de negocio (`clean`) |
| Vista | `tickets/views.py` | Lógica: filtros, CRUD, panel, cambio de estado |
| Plantilla | `tickets/templates/` | HTML con Bootstrap 5 |
| URLs | `tickets/urls.py`, `config/urls.py` | Rutas de la aplicación |
| Formularios | `tickets/forms.py` | `ModelForm` con validaciones |

### Modelo de datos

```
CategoriaFalla 1 ──< TicketSoporte >── 1 Solicitante
                          │
                          └── N ── 1 Tecnico (opcional hasta resolver/cerrar)
```

- `TicketSoporte.categoria` → `CategoriaFalla` (PROTECT)
- `TicketSoporte.solicitante` → `Solicitante` (PROTECT)
- `TicketSoporte.tecnico` → `Tecnico` (SET_NULL, puede estar vacío)
- Campos de fecha y prioridad: `fecha_creacion`, `fecha_cierre`, `prioridad` (Baja, Media, Alta, Urgente)

## Instalación y ejecución

Requisitos: Python 3.10 o superior.

```bash
# 1. Clonar el repositorio
git clone <URL-DEL-REPOSITORIO>
cd <carpeta-del-proyecto>

# 2. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Crear la base de datos
python manage.py migrate

# 5. (Opcional) Cargar datos de ejemplo y el usuario demo
python manage.py cargar_datos

# 6. Ejecutar el servidor
python manage.py runserver
```

Abrir http://127.0.0.1:8000/ e iniciar sesión.

- Usuario demo (si cargaste los datos de ejemplo): `demo` / `demo12345`
- Para crear tu propio usuario: `python manage.py createsuperuser`

## Pruebas

```bash
python manage.py test
```

## Estructura del proyecto

```
config/            Configuración del proyecto (settings, urls)
tickets/           Aplicación principal
  models.py        Modelos y reglas de negocio
  forms.py         Formularios y validaciones
  views.py         Vistas (CRUD, filtros, panel)
  urls.py          Rutas
  admin.py         Registro en el admin
  tests.py         Pruebas automáticas
  templates/       Plantillas HTML (Bootstrap)
  management/      Comando cargar_datos
```

## Autora

Camila — Tecnología en Análisis y Desarrollo de Software, SENA Centro Minero.
