# Documentación del proyecto SGIL — 1-12

Resumen de **todo el sistema** (back + front + despliegue + pruebas) para preparar la demo y la defensa oral de la EVA3.
Complementa, no reemplaza: el detalle de cada endpoint está en el [README](../README.md), la lista de tests en [pruebas.md](pruebas.md), los resultados de carga en [pruebas-carga.md](pruebas-carga.md) y los planes en [plan-eva2-backend.md](plan-eva2-backend.md) y [plan-eva3.md](plan-eva3.md).

> Regla de la defensa: explica siempre **con un ejemplo de nuestro sistema**. No "un serializer valida datos", sino "el `MovimientoSerializer` revisa que no saques más unidades de las que hay".

---

## Índice

1. [El sistema en 1 minuto](#1-el-sistema-en-1-minuto)
2. [Arquitectura: cómo se conecta todo](#2-arquitectura-cómo-se-conecta-todo)
3. [Cómo correrlo en local](#3-cómo-correrlo-en-local)
4. [Cómo ejecutar los tests](#4-cómo-ejecutar-los-tests)
5. [Despliegue: lo que hicimos con Render](#5-despliegue-lo-que-hicimos-con-render)
6. [Despliegue: lo que hicimos con Vercel](#6-despliegue-lo-que-hicimos-con-vercel)
7. [Pruebas de carga con Locust](#7-pruebas-de-carga-con-locust)
8. [Código clave, explicado](#8-código-clave-explicado)
9. [Qué cambió de la EVA2 a la EVA3](#9-qué-cambió-de-la-eva2-a-la-eva3)
10. [Preguntas de defensa](#10-preguntas-de-defensa)
11. [Chuleta de comandos](#11-chuleta-de-comandos)
12. [Checklist del día de la demo](#12-checklist-del-día-de-la-demo)

---

## 1. El sistema en 1 minuto

> "El SGIL es el sistema de inventario de los laboratorios de Ciencias Básicas. En la EVA1 hicimos el **front en React + Vite + TypeScript**; en la EVA2, el **back con Django REST Framework**; y en la EVA3 los **conectamos**, los **probamos** (Django TestCase y Jest), los **desplegamos** (back en Render, front en Vercel) y **medimos la carga** con Locust."

| Pieza | Tecnología | Dónde vive |
|---|---|---|
| Front | React + Vite + TypeScript | Repo `Proyecto_C.Basicas_Ucen` → **Vercel** |
| Back | Django 4.2 + DRF 3.16 + gunicorn | Repo `inventarioBackend` → **Render** (Web Service) |
| Base de datos | PostgreSQL | Local (Postgres.app / instalador) y **Render Postgres** |
| Tests back | `APITestCase` (Django TestCase) | `*/tests.py` |
| Tests front | Jest + React Testing Library | Repo del front |
| Carga | Locust | `carga/locustfile.py` |

**Quién hizo qué:**

| Integrante | Back | Extra EVA3 |
|---|---|---|
| Johann | `sgil/`, `usuarios/`, `inventario/` (configuración, roles, inventario, historial, importación del Excel) | Variables de entorno, PostgreSQL, CORS, despliegue Render + Vercel, conexión del front |
| Martín | `reservas/` (reservas y disponibilidad) | Tests de reservas, Locust |
| Diego | `incidencias/` (incidencias y alertas) | Tests de incidencias/alertas, `docs/pruebas.md` |

**Números para recordar:** 3 roles (encargado, docente, departamento) · 5 estados de una unidad (disponible, en uso, dañado, en mantención, dado de baja) · páginas de **18** en la API · **75 tests** en el back (24 inventario, 22 incidencias, 18 reservas, 11 usuarios) · 5 escenarios de carga (C1–C5) · ~150 recursos reales cargados desde el Excel en producción.

---

## 2. Arquitectura: cómo se conecta todo

```
  Navegador del usuario
        │
        │ 1. Descarga la app (HTML + JS)
        ▼
  ┌──────────────────────┐
  │  VERCEL (front)      │  React compilado con "npm run build"
  │  vercel.json:        │  VITE_API_URL = https://<back>.onrender.com/api
  │  todo → index.html   │  (se "pega" dentro del JS al compilar)
  └──────────────────────┘
        │
        │ 2. fetch() con "Authorization: Token <clave>"
        │    (otro dominio → el navegador exige CORS)
        ▼
  ┌──────────────────────┐
  │  RENDER (back)       │  gunicorn sgil.wsgi
  │  Django + DRF        │  CorsMiddleware: permite solo el origen de Vercel
  │  WhiteNoise          │  (CORS_ALLOWED_ORIGINS)
  └──────────────────────┘
        │
        │ 3. SQL por la red interna de Render (DATABASE_URL)
        ▼
  ┌──────────────────────┐
  │  RENDER POSTGRES     │
  └──────────────────────┘
```

**El login, paso a paso:**
1. El front hace `POST /api/token/` con `{"username": "<correo>", "password": "..."}`.
2. Django responde `{"token": "abc123..."}`. El front lo guarda en `localStorage` (`sgil_token`).
3. Pide `GET /api/usuarios/yo/` con `Authorization: Token abc123...` → nombre y **rol**, para armar el menú.
4. Desde ahí, **todas** las peticiones pasan por `pedirApi()` (`src/services/api.ts` del front), que agrega el token y traduce los errores a mensajes.

**Camino de una petición dentro de Django** (ej: `POST /api/recursos/`):

```
sgil/urls.py → inventario/urls.py (DefaultRouter) → autenticación (sesión o token)
→ permiso (EsEncargadoOSoloLectura) → serializer.validate() → modelo.save()
→ PostgreSQL → serializer → JSON (201)
```

En un GET de listado se agregan: **filtros** → **búsqueda** → **orden** → **paginación (18)**.

---

## 3. Cómo correrlo en local

### 3.1 Requisitos

- **Python 3.11 o 3.12** (Django 4.2 no soporta oficialmente 3.13).
- **PostgreSQL 16+**: Postgres.app en macOS, instalador oficial (con pgAdmin y SQL Shell) en Windows.
- **Node.js** (para el front).

### 3.2 Back

**1. Crear la base** (una vez, o cada vez que quieras dejarla limpia). El script [bd/crear_bd.sql](../bd/crear_bd.sql) borra y crea `sgil_db` y el usuario `sgil` / `sgil123` con permiso `CREATEDB` (lo necesitan los tests).

```bash
# macOS
psql -U postgres -f bd/crear_bd.sql        # o: psql -d postgres -f bd/crear_bd.sql
```
```
-- Windows: abrir "SQL Shell (psql)", Enter hasta la clave de postgres, y:
\i 'C:/ruta/al/repo/bd/crear_bd.sql'
```

**2. Entorno virtual, tablas, datos y servidor:**

```powershell
py -3.11 -m venv venv              # macOS: python3.11 -m venv venv
venv\Scripts\activate              # macOS: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata usuarios inventario reservas incidencias
python manage.py runserver
```

**3. Probar:** abrir **http://127.0.0.1:8000/api/** → **Log in** con un usuario de prueba (clave `prueba123`):

| Correo | Rol |
|---|---|
| `encargado@prueba.cl` | Encargado (puede todo) |
| `docente@prueba.cl` | Docente (lee inventario, crea sus reservas) |
| `departamento@prueba.cl` | Departamento (solo lee) |

En local **no hay que definir variables de entorno**: `settings.py` trae valores por defecto (DEBUG=True, base local, CORS para `localhost:5173`).

### 3.3 Front (para ver el sistema completo)

```bash
cd Proyecto_C.Basicas_Ucen
npm install
cp .env.example .env               # contiene VITE_API_URL=http://127.0.0.1:8000/api
npm run dev                        # abre http://localhost:5173
```

El back tiene que estar corriendo al mismo tiempo (`runserver`). Si el front muestra error de CORS en la consola, revisa que estés entrando por `localhost:5173` (es el origen que el back permite por defecto).

### 3.4 Problemas típicos

| Síntoma | Solución |
|---|---|
| `connection refused` | PostgreSQL apagado: `services.msc` → postgresql → Iniciar (Windows), o *Start* en Postgres.app |
| `password authentication failed for user "sgil"` | Falta correr `bd/crear_bd.sql` |
| `loaddata` da clave duplicada | La base ya tenía datos: `crear_bd.sql` → `migrate` → `loaddata` |
| Error de "ejecución de scripts deshabilitada" al activar el venv | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `function unaccent does not exist` | Faltan migraciones: `python manage.py migrate` (la `0004` activa la extensión) |
| Tests piden borrar `test_sgil_db` | Una corrida anterior se cortó: agrega `--noinput` |

---

## 4. Cómo ejecutar los tests

### 4.1 Back (Django)

Con el venv activado y PostgreSQL corriendo. Django crea una base aparte (`test_sgil_db`), la llena con los datos de cada test y la borra al final: **no toca `sgil_db`** y no hace falta `runserver` ni `loaddata`.

| Qué | Comando |
|---|---|
| Todos | `python manage.py test` |
| Una app | `python manage.py test inventario` |
| Una clase | `python manage.py test inventario.tests.ImportarRecursosTests` |
| Un test | `python manage.py test inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada` |

Formato: `app.tests.Clase.metodo`. La lista completa con un comando por test está en [pruebas.md](pruebas.md).

**Los 4 tests de la demo** (rápidos y fáciles de explicar):

| Test | Qué demuestra |
|---|---|
| `incidencias.tests.EstadoIncidenciaTests.test_docente_no_puede_cambiar_el_estado_403` | Permisos por rol: el docente recibe 403 y el estado no cambia |
| `incidencias.tests.RegistrarIncidenciaTests.test_nace_pendiente_aunque_manden_otro_estado` | Regla de negocio: el estado inicial lo pone el sistema |
| `incidencias.tests.AlertasTests.test_alerta_de_reposicion_desaparece_al_reponer` | Las alertas se calculan, no se guardan |
| `inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada` | `transaction.atomic()`: todo o nada |

**Cómo es un test por dentro** (para explicarlo):

```python
class ImportarRecursosTests(APITestCase):
    def setUp(self):                       # corre ANTES de cada test: crea sus propios datos
        self.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        ...

    def test_una_fila_mala_da_400_y_no_guarda_nada(self):
        self.client.force_authenticate(self.encargado)   # "inicia sesión" sin pasar por el login
        respuesta = self.client.post('/api/recursos/importar/', {...}, format='json')
        self.assertEqual(respuesta.status_code, 400)     # Arrange → Act → Assert
        self.assertEqual(Recurso.objects.count(), 0)     # ni las filas buenas se guardaron
```

### 4.2 Front (Jest + React Testing Library)

En el repo del front: `npm test` (todos) o `npx jest ruta/al/archivo.test.ts` (uno). Ahí `config.ts` y los `.css` están "mockeados" para que Jest no dependa de Vite. La lista está en `docs/pruebas.md` del front.

---

## 5. Despliegue: lo que hicimos con Render

Render publica el **back** gratis: un **Web Service** (corre Django con gunicorn) + una base **PostgreSQL** gestionada.

### 5.1 Pasos que seguimos

1. **New → Postgres** (plan Free, región Oregon). De *Connections* se copian dos URLs:
   - **Internal Database URL** → para el Web Service (red interna de Render, más rápida).
   - **External Database URL** → para conectarse desde nuestro computador (cargar fixtures).
2. **New → Web Service** → repo de GitHub, rama `main`, runtime Python 3, plan Free.
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn sgil.wsgi`
3. **Variables de entorno** (Environment):

| Variable | Valor | Por qué |
|---|---|---|
| `PYTHON_VERSION` | `3.11.11` | Render usa 3.13 por defecto y Django 4.2 no la soporta oficialmente |
| `SECRET_KEY` | clave aleatoria (botón *Generate*) | La de `settings.py` es pública en GitHub |
| `DEBUG` | `False` | Que un error no muestre código ni configuración |
| `ALLOWED_HOSTS` | `inventariobackend-0hjz.onrender.com` | Django rechaza peticiones a dominios que no estén aquí (400) |
| `DATABASE_URL` | la Internal Database URL | `dj-database-url` la convierte en `DATABASES` |
| `CORS_ALLOWED_ORIGINS` | la URL de Vercel (con `https://`, sin `/` final) | Para que el navegador deje al front llamar al back |
| `CSRF_TRUSTED_ORIGINS` | `https://inventariobackend-0hjz.onrender.com` | Para que el **Log in** de la API navegable y `/admin/` funcionen en https |

4. **Cargar datos una sola vez**, desde nuestro computador apuntando a la base de Render:
   ```powershell
   $env:DATABASE_URL="<External Database URL>"
   python manage.py loaddata usuarios inventario reservas incidencias
   Remove-Item Env:DATABASE_URL         # vuelve a la base local
   ```
   Después se **cambió la clave del encargado** (la de los fixtures es pública en el README) y el resto del inventario (~150 recursos) se cargó con la **importación del Excel desde el front en Vercel**.
5. Cada **push a `main`** vuelve a desplegar solo.

### 5.2 Qué hace `build.sh`

```bash
set -o errexit                         # si un paso falla, el deploy falla (no queda a medias)
pip install -r requirements.txt        # paquetes
python manage.py collectstatic --noinput   # junta CSS/JS del admin y la API navegable en staticfiles/
python manage.py migrate               # crea/actualiza las tablas en la base de Render
```

Los datos **no** se cargan aquí: si se hiciera `loaddata` en cada deploy, daría error de clave duplicada.

### 5.3 Problemas que resolvimos (y que hay que saber explicar)

| Problema | Causa | Solución en el código |
|---|---|---|
| La API navegable salía **sin estilos** | Con `DEBUG=False` Django no sirve los estáticos, y Render no tiene nginx | **WhiteNoise** (`whitenoise.middleware.WhiteNoiseMiddleware`, justo después de `SecurityMiddleware`) + `collectstatic` en `build.sh` + `STATIC_ROOT` |
| El **Log in** daba error CSRF / enlaces con `http://` | Render recibe en https pero le pasa la petición a gunicorn en http | `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` + `CSRF_TRUSTED_ORIGINS` |
| Cookies expuestas | En producción todo va por https | `SESSION_COOKIE_SECURE` y `CSRF_COOKIE_SECURE` (solo si `DEBUG=False`) |
| Driver de base | MySQL → PostgreSQL | `psycopg[binary]` (viene compilado, funciona en Windows y macOS) + `dj-database-url` |
| Cada petición abría una conexión nueva (lento) | Servidor gratuito | `conn_max_age=600` en `dj_database_url.config()` |
| El servidor **se duerme** | Plan gratuito: tras 15 min sin uso | La primera petición tarda ~50 s. **Abrir la URL unos minutos antes de la demo** |
| La primera página tardaba con 150 recursos | Muchas peticiones del front | Paginación de 9 → **18** (el front pide todas las páginas siguiendo `next`) |

**Para revisar un deploy que falla:** Render → el servicio → **Logs**. El paso de `build.sh` que falló aparece al final.

---

## 6. Despliegue: lo que hicimos con Vercel

Vercel publica el **front** (archivos estáticos compilados). Pasos:

1. **Add New → Project** → importar el repo del front desde GitHub. Vercel detecta **Vite** solo (build: `npm run build`, carpeta de salida: `dist`).
2. **Settings → Environment Variables:** `VITE_API_URL = https://inventariobackend-0hjz.onrender.com/api`.
3. **Deploy.** Cada push a `main` del front vuelve a desplegar.
4. Copiar la URL que entrega Vercel y ponerla en `CORS_ALLOWED_ORIGINS` del back en Render (si no, el navegador bloquea todo con error de CORS).

### 6.1 Las 3 cosas que hay que saber explicar

**a) `vercel.json` (el rewrite)**

```json
{ "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }] }
```

React Router maneja las rutas **en el navegador** (`/inventario`, `/reservas`...). Pero si recargas `/inventario`, el navegador le pide ese archivo a Vercel, que no existe → **404**. El rewrite dice "para cualquier ruta, entrega `index.html`", y después React Router muestra la pantalla correcta.

**b) `VITE_API_URL` se lee al COMPILAR, no al ejecutar**

`src/services/config.ts` es el **único** archivo que lee `import.meta.env.VITE_API_URL`. Vite reemplaza ese valor dentro del JavaScript al hacer `npm run build`. Por eso:
- La URL nunca queda escrita en el código (lo pide la pauta).
- Si cambias la variable en Vercel, **hay que volver a desplegar** (*Redeploy*) para que tome el valor nuevo.
- En local se usa `.env` (no se sube a Git); en el repo solo está `.env.example`.

**c) CORS**

El front (`*.vercel.app`) y el back (`*.onrender.com`) son **dominios distintos**. El navegador, antes de un `fetch` con token, manda una petición **preflight** (`OPTIONS`) preguntando "¿este origen puede llamarte?". `django-cors-headers` responde que sí **solo** si el origen está en `CORS_ALLOWED_ORIGINS`. No usamos `CORS_ALLOW_ALL_ORIGINS = True` porque cualquier página podría usar la API.

`CorsMiddleware` va **antes** de `CommonMiddleware`, para que también agregue los encabezados a las respuestas que `CommonMiddleware` corta antes (como la redirección que agrega el `/` final).

> CORS **no** es seguridad del servidor: lo aplica el navegador. Postman o Locust no pasan por CORS. La seguridad real son el token y los permisos por rol.

---

## 7. Pruebas de carga con Locust

### 7.1 Qué es y cómo funciona nuestro archivo

**Locust** simula muchos usuarios a la vez haciendo peticiones, y mide cuántas peticiones por segundo aguanta el servidor (RPS), cuánto tarda (promedio y **p95**) y cuántas fallan.

En [carga/locustfile.py](../carga/locustfile.py):

- `UsuarioSGIL` (clase base, `abstract = True`): en `on_start` hace **login una sola vez** (`POST /api/token/`) y guarda el token en los encabezados. `wait_time = between(1, 3)` simula a una persona que espera entre clic y clic.
- Cada escenario hereda de ella y define tareas con `@task(n)`; **`n` es el peso** (con `@task(3)` y `@task(1)`, la primera se elige 3 veces más).
- Las claves se leen de variables de entorno (`SGIL_DOCENTE_PASS`, `SGIL_ENCARGADO_PASS`) para no subirlas al repo (en Render la del encargado ya no es `prueba123`).
- Locust va en `carga/requirements.txt` **aparte**: no se instala en Render.

| # | Clase | Qué hace | Rol |
|---|---|---|---|
| C1 | `UsuarioVerInventario` | `GET /api/recursos/`, con `?search=` y `?page=2` | Docente |
| C2 | `UsuarioDisponibilidad` | `GET /api/disponibilidad/` | Docente |
| C3 | `UsuarioReservas` | `POST /api/reservas/` y luego `PATCH` para cancelarla | Docente |
| C4 | `UsuarioAlertas` | `GET /api/alertas/` (calculado, el más pesado) | Encargado |
| C5 | `UsuarioMixto` | Inventario ×5, búsqueda ×3, disponibilidad ×2, reservas ×1 | Docente |

### 7.2 Cómo correrlo

```powershell
pip install -r carga/requirements.txt

# Con interfaz web (http://localhost:8089): elegir usuarios y rampa a mano
locust -f carga/locustfile.py --host=http://localhost:8000

# Sin interfaz: 25 usuarios, 5 nuevos por segundo, 1 minuto, escenario C1, guarda CSV
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m `
       --host=http://localhost:8000 --csv carga/resultados/c1_local_25 UsuarioVerInventario

# Contra Render (máximo 25 usuarios; claves reales por variable de entorno)
$env:SGIL_DOCENTE_PASS = "<clave>"; $env:SGIL_ENCARGADO_PASS = "<clave>"
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m `
       --host=https://inventariobackend-0hjz.onrender.com UsuarioAlertas
```

`-u` = usuarios, `-r` = usuarios nuevos por segundo (rampa), `-t` = duración, la clase al final = el escenario (sin ella mezcla los 5). Los CSV quedan en `carga/resultados/` (ignorados por git).

> Antes de la demo de carga en local, levanta el back con `runserver` (o igual que Render: `gunicorn sgil.wsgi` con `DEBUG=False`, solo en macOS/Linux).

### 7.3 Resultados (resumen)

| Escenario | Local 50 usuarios (prom. / p95) | Render 10 usuarios (prom. / error) | Render 25 usuarios (prom. / p95 / error) |
|---|---|---|---|
| C1 Inventario | 39 ms / 170 ms | 842 ms / 0 % | 2,8 s / 20 s / 0 % |
| C2 Disponibilidad | 33 ms / 150 ms | 841 ms / 0 % | 2,6 s / 19 s / 0 % |
| C3 Reservas | 30 ms / 67 ms | 555 ms / 0 % | 2,2 s / 17 s / 0,2 % |
| C4 Alertas | 27 ms / 130 ms | 891 ms / 0 % | **3,7 s / 22 s** / 0 % |
| C5 Mixto | 38 ms / 150 ms | 840 ms / 0 % | 2,6 s / 19 s / 4,9 % |

### 7.4 Conclusiones (lo que hay que decir)

- **En local, 0 % de error con 50 usuarios** y p95 ≤ 300 ms en todo. El código y la base aguantan.
- **En Render con 10 usuarios, 0 % de error** en los 5 escenarios (promedio < 900 ms).
- **Con 25 en Render, el cuello de botella es la CPU del plan gratuito (0,1 CPU)**, sobre todo en la rampa de logins: el login es lento **a propósito** (Django calcula el hash **PBKDF2** de la clave con cientos de miles de iteraciones para que sea caro adivinarla). Por eso sube el p95.
- Los errores de C5 (4,9 %) fueron **1 solo usuario** cuyo login recibió `502` del proxy de Render al saturarse; sin token, sus 15 peticiones siguientes dieron 403. Los otros 24 funcionaron bien. En C3 hubo 1 `520` transitorio de 464 peticiones.
- **C4 (alertas) es el más pesado en producción**: recorre los 150 recursos y sus unidades en Python en cada petición. Si el inventario creciera mucho, sería el primero en optimizar (caché o calcular en SQL).
- La búsqueda (`?search=`) es la más lenta de C1 por `unaccent` + `icontains` en 4 campos con JOIN a unidades.
- **Qué es p95:** el 95 % de las peticiones tardó eso o menos. Es mejor que el promedio porque muestra lo que viven los usuarios con peor suerte.

---

## 8. Código clave, explicado

### 8.1 Configuración por variables de entorno — [sgil/settings.py](../sgil/settings.py)

```python
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-...')   # default solo para local
DEBUG = os.environ.get('DEBUG', 'True') == 'True'                    # las variables son texto
DATABASES = {'default': dj_database_url.config(
    default='postgres://sgil:sgil123@localhost:5432/sgil_db', conn_max_age=600)}
```

`os.environ.get('X', default)` lee la variable; si no existe, usa el valor local. Así **el mismo código** corre en tu computador y en Render sin cambiar nada. `DEBUG` se compara con `'True'` porque `bool('False')` sería `True`.

### 8.2 Permisos por rol — [usuarios/permisos.py](../usuarios/permisos.py)

```python
class EsEncargadoOSoloLectura(BasePermission):
    def has_permission(self, request, view):
        rol = obtener_rol(request.user)      # lee user.perfil.rol (superusuario = encargado)
        if rol is None:
            return False                     # sin rol → 403
        if es_lectura(request):              # GET, HEAD, OPTIONS
            return True
        return rol == Perfil.ENCARGADO       # escribir → solo encargado
```

- El rol vive en `Perfil` (`OneToOneField` con el `User` de Django), no en el `User`, para no modificar el modelo de Django.
- `has_permission` = para toda la vista. `has_object_permission` = para un objeto (Martín la usa en `EsDuenoOEncargado`: "¿esta reserva es tuya?").

### 8.3 Serializer: mostrar y validar — [inventario/serializers.py](../inventario/serializers.py)

| Herramienta | Ejemplo nuestro |
|---|---|
| `source='categoria.nombre'` | Muestra el nombre de la categoría (otra tabla) en el recurso |
| Serializer anidado `many=True` | Las unidades dentro de la ficha del recurso |
| `SerializerMethodField` | `cantidades` y `cantidad_total` (se calculan, no se guardan) |
| `write_only=True` | `contrasena` del usuario, `numero_unidad_nueva` del movimiento |
| `validate_<campo>()` | `validate_fecha_adquisicion`: no puede ser futura (CA-13.1) |
| `validate()` | Cruza varios campos: no mover más unidades de las que hay |

### 8.4 Movimientos (el historial) — [inventario/movimientos.py](../inventario/movimientos.py)

Las cantidades y el estado de las unidades **solo cambian con un movimiento**, para que todo quede en el historial (RNF-06). Tipos: `cambio_estado`, `entrada`, `salida`, `cambio_ubicacion` (automático al editar la sala/bodega/mueble) y el nuevo **`ajuste`**.

```
POST /api/movimientos/
  → permiso (solo encargado escribe)
  → MovimientoSerializer.validate()  → validar_salida() / validar_entrada() / validar_ajuste()...
  → perform_create: serializer.save(usuario=request.user)     ← nadie registra a nombre de otro
  → create() dentro de transaction.atomic():
        aplicar_movimiento()  → cambia la unidad o las cantidades
        movimiento.save()     → queda en el historial
```

- `transaction.atomic()`: o se guardan **las dos cosas** (el cambio y su registro) o **ninguna**.
- `MovimientoViewSet` tiene `http_method_names = ['get', 'post', 'head', 'options']`: PUT/PATCH/DELETE → **405**. El historial no se edita ni se borra.

**Ajuste de inventario (lo último que agregamos):** después de contar un insumo, el encargado manda las **5 cantidades reales** y un motivo:

```json
{"tipo": "ajuste", "recurso": 8, "motivo": "Conteo de diciembre: un frasco quebrado",
 "cantidad_disponible": 5, "cantidad_en_uso": 0, "cantidad_danado": 0,
 "cantidad_en_mantencion": 0, "cantidad_dado_de_baja": 1}
```

`validar_ajuste()` rechaza: equipos con n° de serie (ahí se cambia cada unidad), cantidades faltantes, cantidades iguales a las actuales y motivo vacío. En el historial queda `valor_anterior` y `valor_nuevo` como texto ("12 disp. · 0 en uso · 1 dañ. ..."). Las 5 cantidades son campos `write_only` del serializer con `min_value=0` (no se aceptan negativos).

### 8.5 Importación del Excel — [inventario/importacion.py](../inventario/importacion.py)

`POST /api/recursos/importar/` (solo encargado). El front lee la planilla, crea las categorías/salas que falten y manda los recursos **por tandas** (máx. 50 por petición).

1. `revisar_filas()` valida **todas** las filas sin tocar la base (reusa `RecursoSerializer` y revisa n° de serie repetidos sin importar mayúsculas).
2. Si alguna falla → **400** con `{"fila": n, "errores": {...}}` y no se guarda nada.
3. Si todas están bien → se guardan dentro de `transaction.atomic()` → **201** con los `ids` creados.

¿Por qué un endpoint y no un POST por recurso? ~16 peticiones en vez de más de 250 contra un servidor gratuito lento, y una tanda nunca queda a medias.

### 8.6 Búsqueda sin tildes — [sgil/busqueda.py](../sgil/busqueda.py)

MySQL ignoraba tildes por su *collation*; **PostgreSQL no**. Lo resolvimos en dos partes:
1. **En la columna:** `search_fields = ['nombre__unaccent', ...]` usa la función `unaccent()` de PostgreSQL (la activa la migración `inventario/0004_extension_unaccent.py` con `UnaccentExtension()`, y requiere `django.contrib.postgres` en `INSTALLED_APPS`).
2. **En el texto buscado:** `BuscadorSinTildes` (hereda de `SearchFilter`) le quita las tildes con `unicodedata.normalize('NFD', ...)`.

Resultado: `?search=multimetro` encuentra "Multímetro". Las mayúsculas ya las ignora `icontains`.

### 8.7 Disponibilidad (Martín) — [reservas/disponibilidad.py](../reservas/disponibilidad.py)

```python
def se_cruzan(inicio1, fin1, inicio2, fin2):
    return inicio1 < fin2 and fin1 > inicio2      # 08:30–10:00 y 10:00–11:00 NO se cruzan
```

Disponibles en un horario = unidades en estado *disponible* (`obtener_cantidades()` de inventario) − las reservadas (no canceladas) que se cruzan. La sala no puede estar reservada por **otro** docente a la misma hora. Al editar, se excluye la propia reserva (`excluir=`) para que no choque consigo misma.

### 8.8 Alertas (Diego) — [incidencias/alertas.py](../incidencias/alertas.py)

Las alertas **no se guardan**: `calcular_alertas()` recorre los recursos en cada petición y arma la lista (reparación = dañados, mantención = en mantención, reposición = disponible ≤ `stock_minimo`). Así cuando se repone un insumo la alerta **desaparece sola** y nunca queda desactualizada. Usa `select_related` y `prefetch_related` para no hacer una consulta por recurso.

### 8.9 Borrar con `PROTECT` sin error 500 — [inventario/views.py](../inventario/views.py)

`borrar_o_avisar()` intenta `delete()`; si hay datos que dependen del objeto (`on_delete=PROTECT`, ej: una categoría con recursos), atrapa `ProtectedError` y responde **400** con un mensaje claro en vez de 500.

---

## 9. Qué cambió de la EVA2 a la EVA3

| Antes (EVA2) | Ahora (EVA3) | Por qué |
|---|---|---|
| MySQL + PyMySQL | **PostgreSQL** + `psycopg[binary]` + `dj-database-url` | Render ofrece Postgres gestionado; `psycopg[binary]` no se compila |
| Valores escritos en `settings.py` | **Variables de entorno** con default local | El mismo código en local y producción; secretos fuera de GitHub |
| Solo API navegable | **Front conectado** con token + CORS | La pauta pide la conexión real |
| Búsqueda sin tildes por la *collation* de MySQL | `unaccent` + `BuscadorSinTildes` | PostgreSQL distingue tildes |
| `runserver` | **gunicorn** + **WhiteNoise** en Render | `runserver` no es para producción; con `DEBUG=False` alguien tiene que servir los estáticos |
| Carga del Excel con un POST por recurso | `POST /api/recursos/importar/` por tandas, atómico | Menos peticiones y nunca a medias |
| Pocas pruebas manuales | **75 tests** del back + Jest en el front + **Locust** | Testing y carga son criterios de la pauta |
| Páginas de 9 | Páginas de **18** | El front pagina en memoria de a 12; 18 = la mitad de peticiones |
| — | Movimiento **ajuste de inventario** | Corregir cantidades después de un conteo, dejando registro |

---

## 10. Preguntas de defensa

Contesta en voz alta antes de abrir la respuesta.

<details><summary><b>¿Qué es CORS y por qué lo necesitamos?</b></summary>

Es una regla del navegador: una página de un dominio (Vercel) no puede leer respuestas de otro dominio (Render) salvo que ese otro dominio lo autorice con encabezados `Access-Control-Allow-Origin`. Lo configuramos con `django-cors-headers` y `CORS_ALLOWED_ORIGINS` (solo la URL del front). No es seguridad del servidor: Postman o Locust no pasan por CORS.
</details>

<details><summary><b>¿Por qué la URL de la API no está escrita en el front?</b></summary>

Porque cambia entre local y producción. Está en la variable `VITE_API_URL` y solo `config.ts` la lee. Vite la reemplaza al compilar, por eso en Vercel hay que configurarla antes de desplegar y hacer redeploy si cambia.
</details>

<details><summary><b>¿Para qué es <code>vercel.json</code>?</b></summary>

Para que al recargar una ruta de React Router (ej: `/inventario`) Vercel entregue `index.html` en vez de un 404. Las rutas las maneja React en el navegador, no existen como archivos.
</details>

<details><summary><b>¿Qué hace gunicorn y por qué no usamos <code>runserver</code> en Render?</b></summary>

`runserver` es un servidor de desarrollo: lento, de un hilo y sin las protecciones de producción. gunicorn es un servidor WSGI de producción que carga `sgil.wsgi` y atiende las peticiones. El Start Command de Render es `gunicorn sgil.wsgi`.
</details>

<details><summary><b>¿Qué hace WhiteNoise?</b></summary>

Sirve los archivos estáticos (CSS y JS del admin y de la API navegable) desde el mismo gunicorn. Con `DEBUG=False` Django no los sirve, y en Render no hay nginx. `collectstatic` los junta en `staticfiles/`, y WhiteNoise además los comprime y les pone un hash en el nombre para el caché.
</details>

<details><summary><b>¿Qué hace <code>build.sh</code> y por qué no carga los datos?</b></summary>

`pip install`, `collectstatic` y `migrate`, en cada deploy. Los fixtures se cargaron una sola vez desde local con la External Database URL: si `loaddata` estuviera en el build, cada push daría error de clave duplicada (o pisaría datos reales).
</details>

<details><summary><b>¿Qué es <code>SECURE_PROXY_SSL_HEADER</code>?</b></summary>

Render recibe la petición en https y se la pasa a gunicorn en http, con el encabezado `X-Forwarded-Proto: https`. Esa configuración le dice a Django que confíe en ese encabezado, así sabe que la conexión original era segura: sin eso, la revisión CSRF del Log in fallaba y los enlaces salían con `http://`.
</details>

<details><summary><b>¿Por qué el login es lo más lento en las pruebas de carga?</b></summary>

Porque Django guarda las claves con PBKDF2, que aplica el hash cientos de miles de veces a propósito: así, si alguien roba la base, adivinar claves es muy caro. Pasa una vez por usuario (después se usa el token). Con 25 logins a la vez, la CPU de 0,1 del plan gratuito se satura.
</details>

<details><summary><b>¿Qué es el p95 y por qué lo reportamos?</b></summary>

El tiempo bajo el cual quedó el 95 % de las peticiones. El promedio esconde los casos lentos; el p95 muestra la experiencia de los usuarios con peor suerte.
</details>

<details><summary><b>¿Cuál fue el cuello de botella y cómo lo mejorarían?</b></summary>

La CPU del plan gratuito de Render, sobre todo en la rampa de logins, y el endpoint de alertas (C4), que recorre todos los recursos en Python. Mejoras: un plan con más CPU o más workers de gunicorn, caché para las alertas o calcularlas con consultas agregadas en SQL.
</details>

<details><summary><b>¿Qué pasa si una fila del Excel viene mala?</b></summary>

`revisar_filas()` revisa toda la tanda antes de guardar. Si una falla, responde 400 con el número de fila y el error, y no se guarda ninguna (ni las buenas). Si todas están bien, se guardan dentro de `transaction.atomic()`. Lo prueba `test_una_fila_mala_da_400_y_no_guarda_nada`.
</details>

<details><summary><b>¿Cómo funciona un test de Django? ¿Toca nuestra base?</b></summary>

`python manage.py test` crea una base vacía `test_sgil_db`, corre cada test (con su `setUp` que crea los datos), y la borra al final. Cada test corre en una transacción que se deshace, así no se afectan entre sí. No toca `sgil_db`. Por eso el usuario `sgil` necesita el permiso `CREATEDB`.
</details>

<details><summary><b>¿Por qué token y no sesión para el front?</b></summary>

La sesión usa cookies y CSRF, pensadas para formularios del mismo dominio. El front está en otro dominio y hace `fetch`: es más simple mandar `Authorization: Token <clave>` en cada petición. La sesión sigue sirviendo para la API navegable.
</details>

<details><summary><b>¿Por qué el ajuste de inventario no sirve para equipos con n° de serie?</b></summary>

Porque en un equipo cada unidad tiene su número y su estado: decir "hay 3 dañados" no dice cuáles. Ahí se cambia el estado de cada unidad con un `cambio_estado`. El ajuste es para insumos y reactivos, que se cuentan por cantidad.
</details>

<details><summary><b>¿Cómo se evita que las alertas queden desactualizadas?</b></summary>

No se guardan: se calculan en cada `GET /api/alertas/` desde el estado actual del inventario. Si se repone un insumo, la próxima consulta ya no la muestra.
</details>

<details><summary><b>¿Por qué los movimientos no se pueden editar ni borrar?</b></summary>

RNF-06: el historial es la trazabilidad. `MovimientoViewSet` solo acepta GET y POST (`http_method_names`); PUT, PATCH y DELETE responden 405. Y como las cantidades solo cambian con un movimiento, ningún cambio queda fuera del historial.
</details>

<details><summary><b>¿Qué pasa si dos encargados mueven la misma unidad al mismo tiempo?</b></summary>

Cada movimiento se valida y se guarda en una transacción. En el caso extremo de dos peticiones exactamente simultáneas, se podría usar `select_for_update()` para bloquear la fila. Para el uso real de un laboratorio no lo consideramos necesario.
</details>

<details><summary><b>¿Por qué la primera petición a Render tarda tanto?</b></summary>

El plan gratuito apaga el servicio tras 15 minutos sin uso. La primera petición lo despierta (~50 s). Por eso se abre la URL antes de la demo.
</details>

---

## 11. Chuleta de comandos

| Comando | Para qué |
|---|---|
| `venv\Scripts\activate` / `source venv/bin/activate` | Activar el venv (Windows / macOS) |
| `pip install -r requirements.txt` | Instalar dependencias del back |
| `python manage.py runserver` | Back en `http://127.0.0.1:8000/` |
| `python manage.py check` | Revisar que no haya errores de configuración |
| `python manage.py makemigrations <app>` | Generar migraciones de **tu** app |
| `python manage.py makemigrations --check` | Confirmar que no falta ninguna migración |
| `python manage.py migrate` | Aplicar migraciones |
| `python manage.py loaddata usuarios inventario reservas incidencias` | Datos de prueba |
| `python manage.py test [app.tests.Clase.metodo]` | Tests |
| `python manage.py shell` | Consola con Django |
| `python manage.py createsuperuser` | Usuario para `/admin/` (cuenta como encargado) |
| `npm run dev` / `npm test` / `npm run build` | Front: desarrollo / tests / compilar |
| `locust -f carga/locustfile.py --host=...` | Pruebas de carga |

**Probar en la consola** (`python manage.py shell`):

```python
from inventario.models import Recurso
r = Recurso.objects.get(pk=1)
r.codigo_ubicacion           # 'B307-B1-M2'
r.obtener_cantidades()       # {'disponible': 12, 'en_uso': 0, 'danado': 1, ...}
r.movimientos.all()          # su historial
from incidencias.alertas import calcular_alertas
calcular_alertas()           # las alertas de ahora
```

**Códigos HTTP que vas a ver:** 200 OK · 201 creado · 204 borrado · 400 datos inválidos (o borrar algo con `PROTECT`) · 403 sin sesión o sin permiso de rol · 404 no existe (o la reserva de otro docente) · 405 método no permitido (DELETE de un movimiento) · 502/520 el proxy de Render (servidor saturado o despertando).

---

## 12. Checklist del día de la demo

**El día antes**
- [ ] `main` actualizado en los dos repos y desplegado (Render y Vercel muestran el último commit).
- [ ] En local: `git pull`, `pip install -r requirements.txt`, `migrate`, y `python manage.py test` en verde.
- [ ] Probar en el front de Vercel: login con los 3 roles, inventario, una reserva, una incidencia, alertas, historial.
- [ ] Tener a mano las claves de producción (la del encargado ya no es `prueba123`).

**10 minutos antes**
- [ ] Abrir la URL de Render (`/api/`) para **despertarlo** y esperar a que cargue con estilos.
- [ ] Abrir el front de Vercel e iniciar sesión.
- [ ] Terminal con el venv activado en `inventarioBackend`, lista para correr un test o un escenario de Locust.
- [ ] PostgreSQL local corriendo (los tests lo necesitan).

**Durante**
- [ ] La demo se hace **desde la URL pública**, no desde localhost.
- [ ] Si piden un test: copiar el comando de [pruebas.md](pruebas.md) y explicar Arrange → Act → Assert.
- [ ] Si piden carga: correr un escenario corto (`-u 10 -t 30s`) y explicar RPS, p95 y % de error.
- [ ] Si algo falla en Render: mostrar **Logs** y explicar qué se ve (es parte de saber desplegar).

**Autoevaluación — puedo explicar sin mirar:**
- [ ] El diagrama de la sección 2 (Vercel → Render → Postgres) y el login con token.
- [ ] Cada variable de entorno de Render y para qué sirve.
- [ ] `vercel.json`, `VITE_API_URL` y CORS.
- [ ] Qué hace `build.sh` y por qué `loaddata` no está ahí.
- [ ] Los 5 escenarios de Locust, sus resultados y el cuello de botella.
- [ ] Un movimiento de principio a fin (incluido el ajuste) y por qué usa `transaction.atomic()`.
- [ ] La importación del Excel por tandas.
- [ ] La búsqueda sin tildes en PostgreSQL.
- [ ] Las partes de Martín (disponibilidad, `se_cruzan`) y de Diego (alertas calculadas, estados de incidencia).
