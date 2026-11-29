-- =====================================================================
-- crear_bd.sql — Crea la base de datos y el usuario de PostgreSQL del SGIL.
--
-- Cómo usarlo (con el superusuario "postgres", ver README sección 2.1):
--   psql -U postgres -f bd/crear_bd.sql
-- Sirve también para dejar la base limpia antes de la demo (borra todo y
-- la crea de nuevo). Después de ejecutarlo: python manage.py migrate
--
-- Se ejecuta con psql y no con el Query Tool de pgAdmin porque
-- DROP/CREATE DATABASE no pueden ir varios juntos en una misma consulta.
-- =====================================================================

-- Borra la base (y la de los tests, si quedó) para partir siempre desde cero.
DROP DATABASE IF EXISTS sgil_db;
DROP DATABASE IF EXISTS test_sgil_db;

-- Usuario que usa Django (ver DATABASES en sgil/settings.py).
-- La contraseña es simple porque es solo la base local de cada integrante.
-- CREATEDB: Django crea su propia base test_sgil_db cuando se ejecutan los tests.
DROP ROLE IF EXISTS sgil;
CREATE ROLE sgil WITH LOGIN PASSWORD 'sgil123' CREATEDB;

-- OWNER sgil: el usuario de Django es dueño de la base y puede crear las tablas.
-- UTF8 permite guardar tildes, ñ y cualquier carácter sin problemas.
CREATE DATABASE sgil_db OWNER sgil ENCODING 'UTF8';
