# SGIL — API REST (EVA2 + EVA3)

Backend del **Sistema de Gestión de Inventario de Laboratorios (SGIL)** del Departamento de Ciencias Básicas, hecho con **Django 4.2 + Django REST Framework 3.16 + PostgreSQL** (en la EVA2 era MySQL; desde la EVA3 es PostgreSQL en local y en producción).

Es el backend del mismo sistema de la EVA1. En esta etapa **no se conecta el frontend** (eso es la Unidad IV): todo se usa y se demuestra desde la **API navegable de DRF**, en el navegador.

Programación de Aplicaciones — Unidad III · Equipo: Johann Cortés, Martín Zepeda Puelles, Diego Cortés.

| Integrante | Área | Apps |
|---|---|---|
| Johann | Base del proyecto, usuarios e inventario | `sgil/`, `usuarios/`, `inventario/` |
| Martín | Reservas | `reservas/` |
| Diego | Incidencias y alertas | `incidencias/` |

Los planes están en [docs/plan-eva2-backend.md](docs/plan-eva2-backend.md) y [docs/plan-eva3.md](docs/plan-eva3.md).

---

## 1. Requisitos

- **Python 3.11 o 3.12**. Django 4.2 no es compatible oficialmente con Python 3.13: si tienes la 3.13, instala también la 3.11 desde python.org.
- **PostgreSQL 16 o superior**:
  - **macOS:** [Postgres.app](https://postgresapp.com/). Ábrelo, presiona *Initialize* y agrega sus comandos a la terminal (una sola vez):
    `sudo mkdir -p /etc/paths.d && echo /Applications/Postgres.app/Contents/Versions/latest/bin | sudo tee /etc/paths.d/postgresapp`
  - **Windows:** el instalador oficial de [postgresql.org](https://www.postgresql.org/download/windows/) (trae **pgAdmin** y **SQL Shell (psql)**). Anota la contraseña del usuario `postgres` y deja el puerto `5432`.
- Git / GitHub Desktop.

Funciona igual en **Windows y macOS**: el driver es `psycopg[binary]`, que ya viene compilado (no hay que instalar nada más).

## 2. Instalación

### 2.1 Crear la base de datos (una sola vez, y cada vez que quieras dejarla limpia)

El script [bd/crear_bd.sql](bd/crear_bd.sql) crea la base `sgil_db` y el usuario `sgil` / `sgil123` que usa Django. Se ejecuta con **psql** (no con el Query Tool de pgAdmin, porque ahí `DROP DATABASE` falla si va junto a otras instrucciones).

**macOS** (terminal, dentro de la carpeta del repo):

```bash
psql -U postgres -f bd/crear_bd.sql
```

Si dice `role "postgres" does not exist`, usa `psql -d postgres -f bd/crear_bd.sql` (Postgres.app crea un superusuario con tu nombre de usuario).

**Windows:** abre **SQL Shell (psql)** desde el menú Inicio, presiona Enter en todo hasta la contraseña de `postgres` y escribe (con `/`, no `\`):

```
\i 'C:/ruta/al/repo/bd/crear_bd.sql'
```

> ⚠️ El script **borra** la base `sgil_db` si ya existía. Úsalo también para dejarla limpia antes de la demo.

Para ver las tablas puedes usar **pgAdmin** (Windows) o **Postico** / pgAdmin (macOS): servidor `localhost`, puerto `5432`, usuario `sgil`, contraseña `sgil123`, base `sgil_db`.

**Variables de entorno:** en local no hay que configurar nada, `settings.py` trae valores por defecto. En producción (Render) se definen las de [.env.example](.env.example): `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL` y `CORS_ALLOWED_ORIGINS` (la URL del front en Vercel; en local se permite `http://localhost:5173`, el de Vite).

### 2.2 Levantar el proyecto

**Windows** (PowerShell, en la terminal de VS Code, dentro de la carpeta del repo):

```powershell
py -3.11 -m venv venv                 # crea el entorno virtual con Python 3.11
venv\Scripts\activate                 # debe aparecer (venv) al inicio de la línea
pip install -r requirements.txt
python manage.py migrate              # crea las tablas en PostgreSQL
python manage.py loaddata usuarios inventario reservas incidencias
python manage.py createsuperuser      # opcional, solo para entrar a /admin/
python manage.py runserver
```

**macOS:**

```bash
python3.11 -m venv venv
source venv/bin/activate
# el resto de los comandos es igual al de Windows
```

Después abre **http://127.0.0.1:8000/api/** e inicia sesión con **Log in** (arriba a la derecha).

### 2.3 Problemas típicos en Windows

| Síntoma | Solución |
|---|---|
| `venv\Scripts\activate` da error de "ejecución de scripts deshabilitada" | Una sola vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y volver a activar |
| `python` abre la Microsoft Store | Usar `py` en vez de `python`, o desactivar los "alias de ejecución de aplicaciones" de Python en Configuración de Windows |
| `connection refused` / `Is the server running on host "localhost"` | PostgreSQL no está corriendo. Windows: `services.msc` → **postgresql-x64-16** → Iniciar. macOS: abrir Postgres.app y presionar *Start* |
| `password authentication failed for user "sgil"` o `database "sgil_db" does not exist` | Falta ejecutar `bd/crear_bd.sql` |
| `No module named 'psycopg'` o `'dj_database_url'` | `pip install -r requirements.txt` con el venv activado |
| `psql` no se reconoce como comando | macOS: falta el paso de `/etc/paths.d` de la sección 1. Windows: usa **SQL Shell (psql)** del menú Inicio |
| VS Code no reconoce Django (subrayado amarillo) | `Ctrl+Shift+P` → *Python: Select Interpreter* → el de `venv` |
| `loaddata` da error de clave duplicada | La base ya tenía datos: ejecuta de nuevo `bd/crear_bd.sql` → `migrate` → `loaddata` |

---

## 3. Usuarios de prueba

Todos tienen la contraseña **`prueba123`**. Se inicia sesión con el **correo**.

| Correo | Nombre | Rol |
|---|---|---|
| `encargado@prueba.cl` | Pedro Soto | Encargado de laboratorio |
| `docente@prueba.cl` | Prof. Ana Morales | Docente |
| `departamento@prueba.cl` | Luis Sergio Torres | Departamento |
| `carlos.fuentes@prueba.cl` | Prof. Carlos Fuentes | Docente |
| `jorge.paredes@prueba.cl` | Prof. Jorge Paredes | Docente |

Los datos del inventario son los mismos del front (`src/data/` de la EVA1): 6 categorías, torres B y C, 5 salas, 10 recursos (con 101 unidades con número de serie) y 4 movimientos del historial. Incluye un insumo bajo su stock mínimo (guantes de nitrilo) para probar las alertas.

---

## 4. Autenticación y permisos

- **Sesión:** el botón **Log in** de la API navegable.
- **Token** (para el front en la Unidad IV): `POST /api/token/` con `username` (el correo) y `password` → `{"token": "..."}`. Después se manda el encabezado `Authorization: Token <clave>`.
- Sin sesión, todos los endpoints responden **403** (salvo la página `/api/`, que solo muestra los enlaces).

| Recurso de la API | Sin sesión | Docente | Departamento | Encargado |
|---|---|---|---|---|
| Categorías, torres, salas, recursos, unidades | 403 | Solo leer | Solo leer | CRUD completo |
| Movimientos (historial) | 403 | 403 | Solo leer | Leer y registrar (no editar ni borrar) |
| Usuarios | 403 | Solo `/yo/` | Solo `/yo/` | Crear, cambiar rol, desactivar |
| Reservas | 403 | Crear; ver, editar y cancelar **solo las suyas** | Leer todas | Leer todas y cancelar |
| Disponibilidad | 403 | Consultar | Consultar | Consultar |
| Incidencias | 403 | 403 | Solo leer | Registrar y avanzar estado (no borrar) |
| Alertas | 403 | 403 | Leer | Leer |

Los permisos están en [usuarios/permisos.py](usuarios/permisos.py).

---

## 5. Endpoints

Todos los listados están **paginados de a 9** (`?page=2`) y aceptan **búsqueda** (`?search=`) y **orden** (`?ordering=campo`, o `-campo` para invertir).

### 5.1 Usuarios (Johann)

| Método | URL | Qué hace |
|---|---|---|
| POST | `/api/token/` | Entrega el token de un usuario |
| GET | `/api/usuarios/yo/` | Datos y rol del usuario conectado (cualquier rol) |
| GET, POST | `/api/usuarios/` | Listar y crear usuarios (con `contrasena`) |
| GET, PUT, PATCH | `/api/usuarios/{id}/` | Ver, cambiar rol, desactivar (`"activo": false`). No hay DELETE |

Filtros: `?perfil__rol=docente`, `?is_active=true`, `?search=morales`.

Reglas: el correo no se repite (CA-15.2); un usuario desactivado no puede iniciar sesión (CA-15.3); siempre debe quedar al menos un encargado activo.

### 5.2 Inventario (Johann)

| Método | URL | Qué hace |
|---|---|---|
| GET, POST | `/api/categorias/` | Categorías con descripción breve (RF-08) |
| GET, POST | `/api/torres/` | Torres (una letra: B, C…) |
| GET, POST | `/api/salas/` | Salas; el código (`B307`) se arma solo. Filtro `?torre=` |
| GET, POST | `/api/recursos/` | Inventario (HU-01, HU-11, HU-12, HU-13) |
| POST | `/api/recursos/importar/` | Carga masiva desde el Excel, por tandas (HU-16). Solo encargado |
| GET, POST | `/api/unidades/` | Unidades con número de serie. Filtros `?recurso=` y `?estado=` |
| GET, POST | `/api/movimientos/` | Historial (HU-06) y registro de cambios de estado, entradas y salidas (HU-02, HU-14) |

Cada uno tiene además `/{id}/` para ver (GET), editar (PUT/PATCH) y eliminar (DELETE), salvo los movimientos, que **no se editan ni se borran** (RNF-06).

**Filtros del inventario** (`/api/recursos/`):

| Filtro | Ejemplo |
|---|---|
| Buscar por nombre, marca o n° de serie (sin importar tildes ni mayúsculas) | `?search=multimetro` |
| Categoría | `?categoria=1` |
| Sala (laboratorio) | `?sala=2` |
| Torre | `?sala__torre=1` |
| Estado (recursos con al menos 1 unidad en ese estado) | `?estado=danado` |
| Antigüedad (fecha de adquisición entre dos fechas) | `?fecha_adquisicion__gte=2024-01-01&fecha_adquisicion__lte=2024-12-31` |
| Orden | `?ordering=-fecha_adquisicion` |

**Ficha de un recurso** (`GET /api/recursos/{id}/`): trae el nombre de la categoría, la sala y la torre, el código de ubicación (`B307-B1-M2`), las cantidades por estado, la cantidad total y sus unidades anidadas.

**Registrar un movimiento** (`POST /api/movimientos/`). El usuario y la fecha se guardan solos. Los equipos e instrumentos se mueven de a una unidad (`unidad`); los insumos y reactivos, por cantidad (`estado_anterior` + `cantidad`):

| Tipo | Campos | Qué hace |
|---|---|---|
| `cambio_estado` | `recurso`, `estado_nuevo`, `motivo` + (`unidad` o `estado_anterior` y `cantidad`) | Pasa unidades de un estado a otro |
| `entrada` | `recurso`, `subtipo` (`adquisicion`, `prestamo`, `reposicion`), `fecha_movimiento` + (`numero_unidad_nueva` o `cantidad`) | Agrega unidades en "disponible" |
| `salida` | `recurso`, `subtipo` (`dano_reparable` → mantención, `dano_irreparable` → dado de baja), `motivo` + (`unidad` o `estado_anterior` y `cantidad`) | Saca unidades por daño |

Al cambiar la sala, la bodega o el mueble de un recurso (`PATCH /api/recursos/{id}/`), el **cambio de ubicación queda solo en el historial** (CA-11.3). Se puede mandar además un `"motivo"` (opcional), que queda escrito en ese registro.

Reglas que valida la API:
- La fecha de adquisición no puede ser futura (CA-13.1).
- El número de serie no se repite dentro de un recurso (CA-12.2).
- No se mueven más unidades de las que hay en ese estado.
- Una unidad dada de baja ya no cambia de estado.
- Las cantidades y el estado de las unidades **solo cambian con un movimiento**, para que todo quede en el historial.
- No se puede eliminar una categoría, sala o torre que todavía tiene recursos o salas (responde 400 con el motivo).

**Carga masiva desde Excel** (`POST /api/recursos/importar/`, solo encargado, HU-16):

El front lee y revisa la planilla, crea las categorías, torres y salas que falten y después manda los recursos **por tandas de 9** (máximo 50 por petición). Cada recurso lleva los mismos campos de `POST /api/recursos/` (con los **id** de `categoria` y `sala`), más:

| Campo extra | Obligatorio | Qué es |
|---|---|---|
| `unidades` | No | Lista de n° de serie (equipos e instrumentos). Cada una se crea en estado *disponible*. No se pueden repetir dentro del recurso (sin importar mayúsculas) |
| `fila` | No | N° de fila del Excel. Si viene, los errores se informan con ese número |

Los recursos sin n° de serie (insumos, reactivos…) usan `cantidad_disponible` en vez de `unidades`.

```json
{
  "recursos": [
    {"fila": 5, "nombre": "Balanza digital", "categoria": 7, "sala": 1, "bodega": "Sala", "mueble": "Sin mueble",
     "marca": "Ohaus", "unidades": ["BAL-01", "BAL-02"]},
    {"fila": 6, "nombre": "Juego de pesas", "categoria": 7, "sala": 1, "bodega": "Sala", "mueble": "Sin mueble",
     "cantidad_disponible": 4}
  ]
}
```

Respuestas:

- **201** → `{"recursos_creados": 2, "unidades_creadas": 2, "ids": [15, 16]}` (los `id` de los recursos nuevos, en el orden de las filas)
- **400** → la tanda **no se guarda entera** (ni las filas buenas), dentro de `transaction.atomic()`:
  ```json
  {"detail": "No se guardó ningún recurso. Corrige las filas con errores y vuelve a enviar la tanda.",
   "errores": [{"fila": 9, "errores": {"nombre": ["Este campo no puede estar en blanco."],
                                       "unidades": ["El número \"x-1\" está repetido en este recurso."]}}]}
  ```
- **403** → docente, departamento o sin sesión.

La lógica está en [inventario/importacion.py](inventario/importacion.py) y los tests en [inventario/tests.py](inventario/tests.py) (`python manage.py test inventario.tests.ImportarRecursosTests`).

<!-- ===== Reservas (Martín) ===== -->
### 5.3 Reservas (Martín)

| Método | URL | Qué hace |
|---|---|---|
| GET, POST | `/api/reservas/` | Listar reservas y crear una (HU-03, HU-07, HU-08) |
| GET, PUT, PATCH | `/api/reservas/{id}/` | Ver, editar o cancelar (`{"cancelada": true}`). No hay DELETE (RNF-06) |
| GET | `/api/disponibilidad/` | Unidades libres y salas libres en un horario (CA-03.2) |

**Permisos por rol:**
- **Docente:** crea reservas (el docente se asigna solo con `perform_create`) y ve, edita y cancela **solo las suyas** ("Mis reservas"). La de otro docente responde 404.
- **Departamento:** solo lectura de todas las reservas.
- **Encargado:** ve todas y puede **cancelarlas**; no crea reservas ni cambia sus datos.

**Validaciones** (en el `validate()` del serializer, con `reservas/disponibilidad.py`):
- La fecha no puede ser pasada (se compara con el día de hoy en Chile) y la hora de fin debe ser posterior a la de inicio (CA-03.3).
- Se reserva al menos 1 unidad y no más de las **disponibles en ese horario**: las disponibles del recurso menos las reservadas en horarios que se cruzan (HU-07, HU-08).
- La sala no puede estar reservada por **otro** docente en ese horario; el mismo docente sí puede reservar varios recursos para su sala (CA-08.3).
- Al editar se valida la reserva completa (lo que cambia junto con lo que ya tenía). Una reserva cancelada no ocupa unidades ni salas.

**Estado** (calculado, CA-03.4): `Programada`, `En curso`, `Realizada` o `Cancelada`.

**Filtros:** `?fecha=2026-12-09`, `?recurso=6`, `?sala=5`, `?cancelada=false`, `?search=química` (asignatura, motivo o recurso), `?ordering=fecha`.

**Disponibilidad:** `/api/disponibilidad/?recurso=6&fecha=2026-12-09&hora_inicio=08:30&hora_fin=10:00` → `{"unidades_disponibles": 0, "salas_libres": [...]}`.

**Datos de prueba:** los termómetros (recurso 6) están todos ocupados el **09/12/2026 de 08:30 a 10:00** (Ana Morales 5 + Jorge Paredes 3, igual que en el front): si otro docente intenta reservar termómetros en ese horario, la API lo impide.
<!-- ===== Fin Reservas (Martín) ===== -->

<!-- ===== Incidencias (Diego) ===== -->
### 5.4 Incidencias y alertas (Diego)

Endpoints para la gestión y auditoría de incidencias (HU-04, HU-10) y panel dinámico de alertas operativas (HU-05, HU-09).

| Método | URL | Qué hace |
|---|---|---|
| GET, POST | `/api/incidencias/` | Listar incidencias y registrar una nueva (HU-04, HU-10) |
| GET, PUT, PATCH | `/api/incidencias/{id}/` | Consultar detalle y avanzar el estado de una incidencia |
| GET | `/api/alertas/` | Panel de alertas calculadas en tiempo real (reparación, mantención, reposición) |

**Permisos por rol:**
- **Docente:** `403 Forbidden` (no tiene acceso ni a incidencias ni al panel de alertas).
- **Departamento:** Solo lectura (`GET`), puede consultar todas las incidencias y ver las alertas operativas.
- **Encargado:** Acceso completo. Registra incidencias, avanza estados y consulta alertas.

**Incidencias (`/api/incidencias/`):**
- **Registro automático:** La fecha (`auto_now_add`), el usuario que la registra (`registrada_por` tomado de `request.user`) y el estado inicial (`pendiente`) se asignan automáticamente.
- **Validaciones de negocio:**
  - Si se marca `hay_afectados: true`, es obligatorio ingresar el `detalle_afectados` (HU-04).
  - Si se asocia una unidad (`unidad`), se valida estrictamente que pertenezca al recurso seleccionado (CA-12.4).
- **Flujo de estados:** Las incidencias solo pueden avanzar en su ciclo de vida (`pendiente` → `en_revision` → `resuelta`). No se permite retroceder el estado (HU-10).
- **Auditoría intacta:** Las incidencias **no se pueden borrar** (`DELETE` responde `405 Method Not Allowed`, RNF-06).
- **Filtros y orden:** `?estado=pendiente`, `?recurso=1`, `?search=fuga`, `?ordering=-fecha`.

**Alertas calculadas (`GET /api/alertas/`):**
- No se almacenan en la base de datos: se calculan en vivo a partir del estado de los recursos y sus unidades para evitar duplicidad y desactualización (CA-05.3, CA-09.4).
- **Tipos de alerta:**
  - `reparacion`: Recursos o unidades con estado `danado`.
  - `mantencion`: Recursos o unidades con estado `en_mantencion`.
  - `reposicion`: Insumos o reactivos con stock disponible menor o igual a su `stock_minimo`.
- **Filtro y paginación:** Permite filtrar por tipo (`?tipo=reposicion`) y entrega el formato paginado con el contador total (`count`), utilizado para el indicador del menú.
<!-- ===== Fin Incidencias (Diego) ===== -->

---

## 6. Estructura del proyecto

```
├── manage.py
├── requirements.txt
├── .env.example              # variables de entorno para producción (Render)
├── build.sh                  # lo que ejecuta Render al desplegar (pip, collectstatic, migrate)
├── bd/crear_bd.sql           # crea la base y el usuario de PostgreSQL
├── docs/plan-eva2-backend.md # plan del equipo (EVA2)
├── docs/plan-eva3.md         # plan del equipo (EVA3)
├── sgil/                     # configuración: settings.py, urls.py, raiz.py (página /api/)
├── usuarios/                 # Perfil (rol), permisos por rol, CRUD de usuarios, /yo/
├── inventario/               # categorías, torres, salas, recursos, unidades e historial
│   ├── ubicacion.py          #   arma el código de ubicación "B307-B1-M2"
│   ├── movimientos.py        #   reglas de cambio de estado, entradas y salidas
│   └── importacion.py        #   carga masiva del Excel (/api/recursos/importar/)
├── reservas/                 # Martín
└── incidencias/              # Diego
```

Relaciones entre modelos:

```
User ──1:1── Perfil (rol: encargado | docente | departamento)

Torre ──< Sala ──< Recurso >── Categoria
                     │
                     ├──< Unidad (n° de serie, estado)
                     └──< Movimiento >── User   (historial)
```

## 7. Antes de subir cambios

```powershell
python manage.py check                       # sin errores
python manage.py makemigrations --check      # no debe quedar nada sin migrar
python manage.py test                        # todos los tests en verde
```

Para probar en una base limpia: `bd/crear_bd.sql` → `migrate` → `loaddata`.

La lista de todos los tests, con el comando para correr cada uno solo, está en [docs/pruebas.md](docs/pruebas.md).

---

## 8. Despliegue en Render

El back se publica en **Render** (gratis): un *Web Service* con gunicorn más una base **PostgreSQL** gestionada. El front va en Vercel y llama a la URL pública de Render.

### 8.1 Crear la base de datos

1. En [dashboard.render.com](https://dashboard.render.com): **New → Postgres**, plan **Free**, región **Oregon** (la misma del Web Service).
2. Cuando esté lista, en **Connections** copia:
   - **Internal Database URL** → para el Web Service (va por la red interna de Render).
   - **External Database URL** → para cargar los fixtures desde tu computador (sección 8.4).
3. Revisa en el panel **cuándo vence** la base gratuita. Si vence antes de la EVA3, usa [Neon](https://neon.tech) (Postgres gratis) y pon su URL en `DATABASE_URL`.

### 8.2 Crear el Web Service

**New → Web Service** → conectar el repo de GitHub, rama `main`, runtime **Python 3**, plan **Free**.

| Campo | Valor |
|---|---|
| Build Command | `./build.sh` |
| Start Command | `gunicorn sgil.wsgi` |

[build.sh](build.sh) hace `pip install -r requirements.txt`, `collectstatic --noinput` y `migrate`. Cada push a `main` vuelve a desplegar solo.

### 8.3 Variables de entorno

En el Web Service → **Environment**. Son las de [.env.example](.env.example), más la versión de Python:

| Variable | Valor | Para qué |
|---|---|---|
| `PYTHON_VERSION` | `3.11.11` | Django 4.2 no es compatible oficialmente con la 3.13, que es la que Render usa por defecto |
| `SECRET_KEY` | una clave larga y aleatoria (botón **Generate**) | Firma sesiones y tokens CSRF. Nunca la de `settings.py` |
| `DEBUG` | `False` | Que un error no muestre el código. Activa también las cookies seguras |
| `ALLOWED_HOSTS` | `sgil-api.onrender.com` | El dominio del back, sin `https://` |
| `DATABASE_URL` | la **Internal Database URL** | La base de Render |
| `CORS_ALLOWED_ORIGINS` | `https://sgil.vercel.app` | La URL del front en Vercel, sin `/` final |
| `CSRF_TRUSTED_ORIGINS` | `https://sgil-api.onrender.com` | El botón **Log in** de la API navegable y `/admin/` en https |

(Cambia `sgil-api` y `sgil` por los nombres reales de los servicios.)

### 8.4 Cargar los datos de prueba (una sola vez)

Después del primer despliegue (que ya corrió `migrate`), desde tu computador, con el venv activado y apuntando a la base de Render con la **External Database URL**:

**macOS:**

```bash
DATABASE_URL="<External Database URL>" python manage.py loaddata usuarios inventario reservas incidencias
```

**Windows (PowerShell):**

```powershell
$env:DATABASE_URL="<External Database URL>"
python manage.py loaddata usuarios inventario reservas incidencias
Remove-Item Env:DATABASE_URL     # vuelve a usar la base local
```

> ⚠️ Hazlo **una sola vez**: si se repite da error de clave duplicada. Después, **cambia la contraseña del encargado** (`PATCH /api/usuarios/{id}/` con `contrasena`), porque `prueba123` está en el README. El resto del inventario se carga con la importación del Excel desde la URL pública del front.

### 8.5 Probar

- Abre `https://sgil-api.onrender.com/api/`: debe verse la API navegable **con sus estilos** (los sirve WhiteNoise) y el **Log in** debe funcionar.
- El plan gratuito **se duerme** tras 15 minutos sin uso: la primera petición tarda unos 50 segundos. Abre la URL unos minutos antes de la demo.
- Si el despliegue falla, revisa **Logs** en Render: el paso de `build.sh` que falló aparece al final.
