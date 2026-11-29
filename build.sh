#!/usr/bin/env bash
# =====================================================================
# build.sh — Lo que ejecuta Render cada vez que se despliega el back (EVA3, J11).
#
# En Render: Settings → Build Command = ./build.sh
# El Start Command es aparte: gunicorn sgil.wsgi (ver README, "Despliegue en Render").
# Corre en el servidor de Render (Linux), no en el computador de cada uno.
# =====================================================================

# -o errexit: si un comando falla, el script se detiene y Render marca el
# despliegue como fallido (así no queda corriendo una versión a medias).
set -o errexit

# 1. Instala los paquetes del back (los mismos de cada computador).
pip install -r requirements.txt

# 2. Junta los estáticos (CSS y JS del admin y de la API navegable) en staticfiles/,
#    que es donde WhiteNoise los busca. --noinput: no pregunta nada (no hay quien responda).
python manage.py collectstatic --noinput

# 3. Crea o actualiza las tablas en la base PostgreSQL de Render (usa DATABASE_URL).
#    Los datos de prueba NO se cargan aquí: se cargan una sola vez desde local (README).
python manage.py migrate
