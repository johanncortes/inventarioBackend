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
- **Render (30-11-2026):** `https://inventariobackend-0hjz.onrender.com` (plan gratuito: 0,1 CPU, 512 MB RAM, `gunicorn sgil.wsgi`, `DEBUG=False`, PostgreSQL gestionado), con los **150 recursos** del Excel ya cargados y 6 salas. Las claves de Render se pasaron por variables de entorno (`SGIL_DOCENTE_PASS`, `SGIL_ENCARGADO_PASS`). Con **10 usuarios** todos los escenarios tuvieron **0 % de error**. Con **25 usuarios**, la CPU compartida del plan gratuito se saturó durante la rampa de logins simultáneos (PBKDF2).

---

## C1 — Ver inventario (`GET /api/recursos/`)

**Clase Locust:** `UsuarioVerInventario` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.1         | 59                | 300      | 0 %     |
| Local   | 25       | 12.5        | 33                | 120      | 0 %     |
| Local   | 50       | 23.9        | 39                | 170      | 0 %     |
| Render  | 10       | 3.7         | 842               | 6500     | 0 %     |
| Render  | 25       | 5.3         | 2784              | 20000    | 0 %     |

> **Conclusión:** en local no hubo errores y el p95 fue de 300 ms o menos, incluso con 50 usuarios. Con 10 usuarios el promedio sale más alto que con 25 porque hay menos peticiones y el login (lento, ver abajo) pesa más en el total, más el "calentamiento" del servidor al partir. En Render (con 150 recursos reales) tampoco hubo errores (0 %), pero los tiempos suben bastante con 25 usuarios (prom. 2,8 s, p95 20 s) por el cuello de CPU de los 25 logins iniciales más la paginación/búsqueda sobre el inventario completo. La búsqueda (`?search=`) es la más lenta del escenario (`unaccent` + `icontains` sobre 4 campos, incluido el JOIN con unidades). La petición más lenta de todas es el login (`/api/token/`): Django calcula el hash PBKDF2 a propósito y ocurre una sola vez por usuario.

---

## C2 — Consultar disponibilidad (`GET /api/disponibilidad/`)

**Clase Locust:** `UsuarioDisponibilidad` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 26                | 72       | 0 %     |
| Local   | 25       | 12.6        | 29                | 110      | 0 %     |
| Local   | 50       | 23.9        | 33                | 150      | 0 %     |
| Render  | 10       | 3.6         | 841               | 6500     | 0 %     |
| Render  | 25       | 5.4         | 2633              | 19000    | 0 %     |

> **Conclusión:** 0 % de error tanto en local como en Render. Aunque la vista calcula la disponibilidad en Python, en local responde en ~30 ms en promedio (p95 150 ms con 50 usuarios). En Render con 10 usuarios responde en ~841 ms promedio; con 25 usuarios la CPU gratuita eleva el promedio a 2,6 s (p95 19 s por la cola de peticiones inicial durante los logins).

---

## C3 — Crear y cancelar reserva (`POST` + `PATCH /api/reservas/`)

**Clase Locust:** `UsuarioReservas` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 10.0        | 20                | 26       | 0 %     |
| Local   | 25       | 24.2        | 24                | 43       | 0 %     |
| Local   | 50       | 46.7        | 30                | 67       | 0 %     |
| Render  | 10       | 6.7         | 555               | 680      | 0 %     |
| Render  | 25       | 7.8         | 2201              | 17000    | 0.2 %   |

> **Conclusión:** en local tuvo 0 % de error (p95 67 ms con 50 usuarios): no hubo conflictos porque cada usuario reserva 1 unidad (sobre un recurso con 26 disponibles) y la cancela de inmediato. En Render con 10 usuarios respondió muy rápido (prom. 555 ms, p95 680 ms, 0 % error); con 25 usuarios alcanzó 7,8 RPS con solo 1 error transitorio `520` del proxy de Render de 464 peticiones (0,2 %). Las escrituras en PostgreSQL no son el cuello de botella.

---

## C4 — Panel de alertas (`GET /api/alertas/`)

**Clase Locust:** `UsuarioAlertas` | **Rol:** Encargado  
*(Endpoint calculado: recorre todos los recursos — el más pesado)*

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 23                | 68       | 0 %     |
| Local   | 25       | 12.6        | 24                | 83       | 0 %     |
| Local   | 50       | 24.0        | 27                | 130      | 0 %     |
| Render  | 10       | 3.5         | 891               | 6800     | 0 %     |
| Render  | 25       | 4.4         | 3701              | 22000    | 0 %     |

> **Conclusión:** en local fue rápido (prom. ~25 ms, p95 130 ms con 50 usuarios) porque los fixtures solo tenían 10 recursos. En Render, ya con los **150 recursos reales** del Excel cargados, sí se notó que **C4 es el escenario más pesado**: con 25 usuarios tuvo el promedio más alto (3,7 s) y p95 de 22 s (aunque sin errores: 0 %). Si el inventario creciera mucho más, sería el primer candidato para optimizar consultas o agregar caché.

---

## C5 — Uso mixto (todos los escenarios)

**Clase Locust:** `UsuarioMixto` | **Rol:** Docente  
Pesos: inventario ×5, búsqueda ×3, disponibilidad ×2, mis reservas ×1

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | 5.2         | 31                | 74       | 0 %     |
| Local   | 25       | 12.6        | 33                | 91       | 0 %     |
| Local   | 50       | 23.7        | 38                | 150      | 0 %     |
| Render  | 10       | 3.4         | 840               | 6300     | 0 %     |
| Render  | 25       | 5.5         | 2591              | 19000    | 4.9 %   |

> **Conclusión:** en local tuvo 0 % de error (p95 150 ms con 50 usuarios) y las RPS crecieron linealmente. En Render con 10 usuarios también mantuvo **0 % de error** (prom. 840 ms). Con 25 usuarios hubo **4,9 % de error** (16 fallos de 326 peticiones) originados por **1 único usuario** cuyo login inicial recibió `502` al saturarse la CPU de Render; al no obtener token, sus 15 peticiones siguientes devolvieron `403`. Los otros 24 usuarios operaron normalmente.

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
$env:SGIL_DOCENTE_PASS = "<clave_docente>"
$env:SGIL_ENCARGADO_PASS = "<clave_encargado>"
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m `
       --host=https://inventariobackend-0hjz.onrender.com `
       --csv carga/resultados/c1_render_25 `
       UsuarioVerInventario
```

Los archivos CSV (`*_stats.csv`, `*_failures.csv`) se guardan en `carga/resultados/` y no se suben al repo (`.gitignore`).

---

## Conclusión general

- Con hasta **50 usuarios en local no hubo ni un error** y el p95 de todos los escenarios fue de 300 ms o menos.
- En **Render** (plan gratuito de 0,1 CPU, con **150 recursos reales** del Excel), con **10 usuarios todos los escenarios tuvieron 0 % de error** y promedios bajo 900 ms. Con **25 usuarios**, la CPU gratuita se convierte en el cuello de botella durante la rampa inicial de logins (PBKDF2), elevando el p95 a ~17–22 s y provocando 1 fallo aislado de gateway (`502` en C5 y `520` en C3).
- **Lo más lento por petición es el login** (hash PBKDF2 intencional para seguridad, ocurre una vez por sesión).
- **El endpoint de datos más pesado en producción es `/api/alertas/` (C4)** cuando hay 150 recursos (prom. 3,7 s con 25 usuarios en Render), seguido de la búsqueda (`?search=`) por `unaccent` + JOIN con unidades.

> [!NOTE]
> Los CSV de cada corrida quedan en `carga/resultados/` (ignorados por git).
