# Resultados de pruebas de carga — SGIL (EVA3 — M6)

Escenarios ejecutados con **Locust** contra el backend desplegado en Render y en local.
Archivo de escenarios: `carga/locustfile.py`.

```
# Comando general (reemplazar la clase, c1 y 25 según el escenario y los usuarios).
# La clase va al final; si se omite, Locust mezcla los 5 escenarios a la vez.
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m \
       --host=http://localhost:8000 \
       --csv carga/resultados/c1_local_25 UsuarioVerInventario
```


## Condiciones de las corridas locales (29-11-2026)

- **Servidor:** `gunicorn sgil.wsgi` con `DEBUG=False` (el mismo Start Command de Render, 1 worker), en un MacBook (6 núcleos), contra PostgreSQL 17 local.
- **Datos:** los fixtures (`loaddata usuarios inventario reservas incidencias`) en una base aparte: 10 recursos, 5 usuarios.
- **Locust 2.32.3:** `-r 5` (5 usuarios nuevos por segundo), `-t 1m`, espera de 1 a 3 s entre tareas (`wait_time`). Cada usuario hace login una vez en `on_start` (cuenta en las tablas).
- Las 15 corridas (5 escenarios × 10, 25 y 50 usuarios) terminaron con **0 % de error**.
- **Render:** pendiente hasta el despliegue (J11). Ahí correr con máximo 25 usuarios y abrir la URL antes (el plan gratuito se duerme).

---

## C1 — Ver inventario (`GET /api/recursos/`)

**Clase Locust:** `UsuarioVerInventario` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.1         | 59                | 300      | 0 %     |
| Local   | 25       | 12.5        | 33                | 120      | 0 %     |
| Local   | 50       | 23.9        | 39                | 170      | 0 %     |
| Render  | 10       | pendiente   | pendiente         | pendiente | pendiente |
| Render  | 25       | pendiente   | pendiente         | pendiente | pendiente |

> **Conclusión:** sin errores y con p95 de 300 ms o menos, incluso con 50 usuarios. Con 10 usuarios el promedio sale más alto que con 25 porque hay menos peticiones y el login (lento, ver abajo) pesa más en el total, más el "calentamiento" del servidor al partir. La búsqueda (`?search=`) es la más lenta del escenario (p95 150 ms con 50 usuarios), porque usa `unaccent` + `icontains` sobre 4 campos, incluido el n° de serie de las unidades (un JOIN). La petición más lenta de todas es el login (`/api/token/`, ~185 ms en promedio): Django calcula el hash de la contraseña a propósito (PBKDF2) y pasa una sola vez por usuario.

---

## C2 — Consultar disponibilidad (`GET /api/disponibilidad/`)

**Clase Locust:** `UsuarioDisponibilidad` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 26                | 72       | 0 %     |
| Local   | 25       | 12.6        | 29                | 110      | 0 %     |
| Local   | 50       | 23.9        | 33                | 150      | 0 %     |
| Render  | 10       | pendiente   | pendiente         | pendiente | pendiente |
| Render  | 25       | pendiente   | pendiente         | pendiente | pendiente |

> **Conclusión:** sin errores. Aunque la vista calcula la disponibilidad en Python, con los datos de prueba responde en ~30 ms en promedio y p95 150 ms con 50 usuarios: no es un cuello de botella a este volumen.

---

## C3 — Crear y cancelar reserva (`POST` + `PATCH /api/reservas/`)

**Clase Locust:** `UsuarioReservas` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 10.0        | 20                | 26       | 0 %     |
| Local   | 25       | 24.2        | 24                | 43       | 0 %     |
| Local   | 50       | 46.7        | 30                | 67       | 0 %     |
| Render  | 10       | pendiente   | pendiente         | pendiente | pendiente |
| Render  | 25       | pendiente   | pendiente         | pendiente | pendiente |

> **Conclusión:** 0 % de error: no hubo conflictos de disponibilidad, porque cada usuario reserva 1 unidad y la cancela de inmediato (las canceladas no ocupan unidades). Es el escenario con más peticiones por segundo (crea + cancela) y aun así el p95 queda en 67 ms con 50 usuarios: las escrituras en PostgreSQL no son el cuello de botella.

---

## C4 — Panel de alertas (`GET /api/alertas/`)

**Clase Locust:** `UsuarioAlertas` | **Rol:** Encargado  
*(Endpoint calculado: recorre todos los recursos — el más pesado)*

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 23                | 68       | 0 %     |
| Local   | 25       | 12.6        | 24                | 83       | 0 %     |
| Local   | 50       | 24.0        | 27                | 130      | 0 %     |
| Render  | 10       | pendiente   | pendiente         | pendiente | pendiente |
| Render  | 25       | pendiente   | pendiente         | pendiente | pendiente |

> **Conclusión:** contra lo esperado, fue el más rápido (promedio ~25 ms, p95 130 ms con 50 usuarios), muy lejos del límite de 2 s. La razón es el volumen: con los fixtures hay solo 10 recursos que recorrer. Con el inventario real (~150 recursos de la planilla) el cálculo crece; conviene repetir C4 contra Render después de la carga del Excel.

---

## C5 — Uso mixto (todos los escenarios)

**Clase Locust:** `UsuarioMixto` | **Rol:** Docente  
Pesos: inventario ×5, búsqueda ×3, disponibilidad ×2, mis reservas ×1

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 31                | 74       | 0 %     |
| Local   | 25       | 12.6        | 33                | 91       | 0 %     |
| Local   | 50       | 23.7        | 38                | 150      | 0 %     |
| Render  | 10       | pendiente   | pendiente         | pendiente | pendiente |
| Render  | 25       | pendiente   | pendiente         | pendiente | pendiente |

> **Conclusión:** el uso mixto se comporta igual que los escenarios por separado: 0 % de error y p95 150 ms con 50 usuarios. Las RPS crecen en proporción a los usuarios (5 → 12,6 → 23,7), así que el servidor no se saturó: el límite lo pone la espera entre tareas (1 a 3 s), no el back.

---

## Cómo reproducir

```powershell
# 1. Instalar Locust (solo la primera vez):
pip install -r carga/requirements.txt

# 2. Levantar el backend local:
python manage.py runserver

# 3. Correr un escenario headless (ej. C1, 25 usuarios, local):
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m `
       --host=http://localhost:8000 `
       --csv carga/resultados/c1_local_25 `
       UsuarioVerInventario

# 4. Contra Render (máximo 25 usuarios para no sobrecargar el plan gratuito):
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m `
       --host=https://sgil.onrender.com `
       --csv carga/resultados/c1_render_25 `
       UsuarioVerInventario
```

Los archivos CSV (`*_stats.csv`, `*_failures.csv`) se guardan en `carga/resultados/` y no se suben al repo (`.gitignore`).

---

## Conclusión general

- Con hasta **50 usuarios en local no hubo ni un error** y el p95 de todos los escenarios fue de 300 ms o menos.
- **Lo más lento es el login** (~185 ms): es a propósito, porque el hash de la contraseña es costoso para que no se pueda adivinar por fuerza bruta. Ocurre una vez por sesión.
- **El endpoint de datos más lento es la búsqueda** (`?search=`, p95 hasta 150 ms), por `unaccent` y el JOIN con las unidades. Si el inventario creciera mucho, sería el primero en optimizar (índice de texto).
- Las RPS suben en proporción a los usuarios, así que **el back no llegó a saturarse**. En Render el límite real será el plan gratuito (0,1 CPU, 1 worker) y el "despertar" del servicio: por eso allá se prueba con 10 y 25.

> [!NOTE]
> Las filas de Render se completan después del despliegue (J11). Los CSV de cada corrida quedan en `carga/resultados/` (ignorados por git).
