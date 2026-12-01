"""
Configuración del proyecto SGIL (Sistema de Gestión de Inventario de Laboratorios).

Aquí se registran las apps, la base de datos, el idioma y la configuración de
Django REST Framework. Es un archivo compartido: cada integrante agrega lo suyo
dentro de sus marcadores (# ===== Área (Nombre) ===== ... # ===== Fin ... =====).

EVA3: los datos que cambian entre el computador de cada uno y el servidor
(clave secreta, DEBUG, hosts permitidos, base de datos) se leen de variables de entorno.
En local no hay que configurar nada: se usan los valores por defecto.
En Render se definen en el panel (ver .env.example).
"""

import os
from pathlib import Path

import dj_database_url  # convierte DATABASE_URL en la configuración de la base

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# ===== Variables de entorno (Johann) =====
# os.environ.get('NOMBRE', valor_por_defecto) lee la variable del sistema; si no
# existe, usa el valor por defecto. Los valores por defecto sirven SOLO para local.

# Clave con la que Django firma sesiones y tokens CSRF. En producción tiene que ser
# otra y secreta, por eso no se escribe en el código (la de abajo ya es pública en GitHub).
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-7hc21+8r@d&9-@kot(^gu4!kp1%kzk&@zj^pmlt47wic#@41zm',
)

# Las variables de entorno siempre son texto: "True" o "False".
# Por eso se compara con 'True' para obtener un booleano de verdad.
# En producción va DEBUG=False, así un error no muestra el código ni la configuración.
DEBUG = os.environ.get('DEBUG', 'True') == 'True'

# Dominios desde los que se puede llamar al back, separados por coma.
# Ejemplo en Render: ALLOWED_HOSTS=sgil-api.onrender.com
# split(',') arma la lista y strip() quita los espacios que hayan quedado.
ALLOWED_HOSTS = []
for host in os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(','):
    if host.strip():
        ALLOWED_HOSTS.append(host.strip())

# CORS: el navegador bloquea un fetch del front (http://localhost:5173 o Vercel)
# hacia el back (otro dominio) salvo que el back diga que ese origen está permitido.
# Aquí va la lista de orígenes del front, separados por coma (con https:// y sin "/" final).
# Ejemplo en Render: CORS_ALLOWED_ORIGINS=https://sgil.vercel.app
# Por defecto, el servidor de desarrollo de Vite (npm run dev).
# No se usa CORS_ALLOW_ALL_ORIGINS = True: dejaría que cualquier página usara la API.
CORS_ALLOWED_ORIGINS = []
for origen in os.environ.get('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(','):
    if origen.strip():
        CORS_ALLOWED_ORIGINS.append(origen.strip())

# Orígenes https desde los que se acepta un formulario con token CSRF (con https://).
# Hace falta para el botón "Log in" de la API navegable y el /admin/ en Render:
# en https, Django revisa que el formulario venga de un origen de esta lista.
# Ejemplo en Render: CSRF_TRUSTED_ORIGINS=https://sgil-api.onrender.com
# (El front no lo necesita: usa token, no sesión ni formularios de Django).
CSRF_TRUSTED_ORIGINS = []
for origen in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(','):
    if origen.strip():
        CSRF_TRUSTED_ORIGINS.append(origen.strip())

# Solo en producción (DEBUG=False), donde todo va por https.
if not DEBUG:
    # Render recibe la petición en https y se la pasa a gunicorn en http, avisando con el
    # encabezado X-Forwarded-Proto: https. Así Django sabe que la conexión original era segura
    # (si no, la revisión de CSRF fallaría y los enlaces de la API navegable saldrían con http://).
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    # Las cookies de sesión y de CSRF solo viajan por https (nadie las puede leer en el camino).
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
# ===== Fin Variables de entorno (Johann) =====


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Funciones propias de PostgreSQL. La usamos para el lookup __unaccent
    # (buscar sin importar tildes: "multimetro" encuentra "Multímetro").
    'django.contrib.postgres',

    # Paquetes externos (están en requirements.txt)
    'rest_framework',             # Django REST Framework: serializers, vistas y API navegable
    'rest_framework.authtoken',   # crea la tabla de tokens para /api/token/ (Unidad IV)
    'django_filters',             # filtros con formulario en la API navegable
    'corsheaders',                # CORS: deja que el front (otro dominio) llame a la API (EVA3)

    # ===== Usuarios e inventario (Johann) =====
    'usuarios',
    'inventario',
    # ===== Fin Usuarios e inventario (Johann) =====

    # ===== Reservas (Martín) =====
    'reservas',
    # ===== Fin Reservas (Martín) =====

    # ===== Incidencias (Diego) =====
    'incidencias',
    # ===== Fin Incidencias (Diego) =====
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # WhiteNoise (EVA3, despliegue): sirve los archivos estáticos (CSS y JS del admin
    # y de la API navegable) desde gunicorn. Con DEBUG=False Django ya no los sirve
    # solo, y Render no tiene otro servidor para eso. Va justo después de
    # SecurityMiddleware, como pide la documentación de WhiteNoise.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    # CorsMiddleware va ANTES de CommonMiddleware: tiene que agregar los encabezados
    # CORS incluso a las respuestas que CommonMiddleware corta antes (por ejemplo,
    # la redirección que agrega el "/" final), o el navegador las bloquea.
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'sgil.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'sgil.wsgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

# Base de datos PostgreSQL (EVA3), en local y en producción.
# dj_database_url.config() lee la variable DATABASE_URL y la convierte en el
# diccionario que espera Django (ENGINE, NAME, USER, PASSWORD, HOST, PORT).
# Así Render entrega una sola URL con todo y no hay que separar los datos a mano.
# Si DATABASE_URL no existe, se usa la base local de cada uno (bd/crear_bd.sql):
#   postgres://usuario:clave@servidor:puerto/base
# conn_max_age=600 reutiliza la conexión hasta 10 minutos en vez de abrir una
# nueva en cada petición (el servidor gratuito es lento para conectarse).
# El driver es psycopg (trae binarios para Windows y macOS: no se compila nada).
DATABASES = {
    'default': dj_database_url.config(
        default='postgres://sgil:sgil123@localhost:5432/sgil_db',
        conn_max_age=600,
    ),
}


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

# Español de Chile: los mensajes de error de Django y DRF salen en español.
LANGUAGE_CODE = 'es-cl'

# Hora de Chile. Django guarda las fechas en UTC en la base (USE_TZ = True)
# y las convierte a esta zona horaria al mostrarlas.
TIME_ZONE = 'America/Santiago'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = 'static/'

# Carpeta donde "collectstatic" junta los estáticos de todas las apps (admin, DRF...)
# para que WhiteNoise los sirva en producción. No se sube a Git (.gitignore).
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Cómo se guardan los archivos (Django 4.2+):
# - default: los archivos subidos (no usamos, se deja el de Django).
# - staticfiles: en producción, WhiteNoise los comprime (gzip) y les agrega un hash al
#   nombre (style.a1b2c3.css), así el navegador los guarda en caché sin quedarse con una
#   versión vieja. Eso exige haber corrido collectstatic (lo hace build.sh en Render).
#   En local (DEBUG=True) se usa el normal de Django, para no tener que correr
#   collectstatic antes de runserver ni antes de los tests.
ALMACEN_ESTATICOS = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
if DEBUG:
    ALMACEN_ESTATICOS = 'django.contrib.staticfiles.storage.StaticFilesStorage'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': ALMACEN_ESTATICOS,
    },
}

# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Configuración de Django REST Framework (se aplica a todas las vistas de la API).
REST_FRAMEWORK = {
    # Cómo sabe la API quién es el usuario:
    'DEFAULT_AUTHENTICATION_CLASSES': [
        # Sesión: es la que usa el botón "Log in" de la API navegable.
        'rest_framework.authentication.SessionAuthentication',
        # Token: el front (Unidad IV) manda "Authorization: Token <clave>".
        'rest_framework.authentication.TokenAuthentication',
    ],
    # Por defecto, todo pide haber iniciado sesión (sin sesión → 403).
    # Cada vista agrega después sus permisos por rol (usuarios/permisos.py).
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    # Filtrar (?categoria=2), buscar (?search=) y ordenar (?ordering=) en los listados.
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    # Paginación por número de página (?page=2).
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    # Eran 9 (CA-01.3, grilla de 3x3). Desde la EVA3 el front pide TODAS las páginas
    # (sigue el campo "next") y pagina en memoria de a 12, así que este número ya no
    # cambia lo que se ve: solo cuántas peticiones hace el front. Con 18 son más o
    # menos la mitad que con 9 (cada página extra es un GET y un preflight de CORS).
    'PAGE_SIZE': 18,
}
