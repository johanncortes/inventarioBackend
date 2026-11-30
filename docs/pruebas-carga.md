# Resultados de pruebas de carga — SGIL (EVA3 — M6)

Escenarios ejecutados con **Locust** contra el backend desplegado en Render y en local.
Archivo de escenarios: `carga/locustfile.py`.

```
# Comando general (reemplazar C1 y 25 según el escenario y los usuarios):
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m \
       --host=http://localhost:8000 \
       --csv carga/resultados/c1_local_25
```

---

## C1 — Ver inventario (`GET /api/recursos/`)

**Clase Locust:** `UsuarioVerInventario` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | —           | —                 | —        | —       |
| Local   | 25       | —           | —                 | —        | —       |
| Local   | 50       | —           | —                 | —        | —       |
| Render  | 10       | —           | —                 | —        | —       |
| Render  | 25       | —           | —                 | —        | —       |

> **Conclusión:** *(completar después de correr los escenarios)*  
> Cuello de botella esperado: consultas al inventario con `select_related` en Postgres.

---

## C2 — Consultar disponibilidad (`GET /api/disponibilidad/`)

**Clase Locust:** `UsuarioDisponibilidad` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | —           | —                 | —        | —       |
| Local   | 25       | —           | —                 | —        | —       |
| Render  | 10       | —           | —                 | —        | —       |
| Render  | 25       | —           | —                 | —        | —       |

> **Conclusión:** *(completar después de correr los escenarios)*  
> La vista calcula en Python iterando reservas del día: puede ser más lenta que un filtro SQL puro.

---

## C3 — Crear y cancelar reserva (`POST` + `PATCH /api/reservas/`)

**Clase Locust:** `UsuarioReservas` | **Rol:** Docente

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | —           | —                 | —        | —       |
| Local   | 25       | —           | —                 | —        | —       |
| Render  | 10       | —           | —                 | —        | —       |
| Render  | 25       | —           | —                 | —        | —       |

> **Conclusión:** *(completar después de correr los escenarios)*  
> Escrituras concurrentes pueden generar conflictos de disponibilidad (400 esperados).

---

## C4 — Panel de alertas (`GET /api/alertas/`)

**Clase Locust:** `UsuarioAlertas` | **Rol:** Encargado  
*(Endpoint calculado: recorre todos los recursos — el más pesado)*

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | —           | —                 | —        | —       |
| Local   | 25       | —           | —                 | —        | —       |
| Render  | 10       | —           | —                 | —        | —       |
| Render  | 25       | —           | —                 | —        | —       |

> **Conclusión:** *(completar después de correr los escenarios)*  
> Esperamos el tiempo más alto aquí. Si supera 2 s con 25 usuarios, considerar caché o índices.

---

## C5 — Uso mixto (todos los escenarios)

**Clase Locust:** `UsuarioMixto` | **Rol:** Docente  
Pesos: inventario ×5, búsqueda ×3, disponibilidad ×2, mis reservas ×1

| Entorno | Usuarios | RPS promedio | Tiempo prom. (ms) | p95 (ms) | % error |
|---------|----------|-------------|-------------------|----------|---------|
| Local   | 10       | —           | —                 | —        | —       |
| Local   | 25       | —           | —                 | —        | —       |
| Local   | 50       | —           | —                 | —        | —       |
| Render  | 10       | —           | —                 | —        | —       |
| Render  | 25       | —           | —                 | —        | —       |

> **Conclusión:** *(completar después de correr los escenarios)*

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
       --class-picker UsuarioVerInventario `
       --csv carga/resultados/c1_local_25

# 4. Contra Render (máximo 25 usuarios para no sobrecargar el plan gratuito):
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m `
       --host=https://sgil.onrender.com `
       --class-picker UsuarioVerInventario `
       --csv carga/resultados/c1_render_25
```

Los archivos CSV (`*_stats.csv`, `*_failures.csv`) se guardan en `carga/resultados/` y no se suben al repo (`.gitignore`).

---

> [!NOTE]
> Las celdas con `—` se rellenan después de correr los escenarios. Los resultados CSV quedan en `carga/resultados/` (ignorados por git).
