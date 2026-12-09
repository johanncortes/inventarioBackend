# Guía completa de presentación — Pruebas de carga (Martín)

Guía paso a paso para descargar el repositorio mañana y ejecutar **cualquier prueba que pida el docente** en vivo, indicando exactamente **en qué ventana va cada comando**.

---

## Paso 1: Descargar el repo e instalar Locust (una sola vez)

**Dónde va:** en **PowerShell** (dentro de la carpeta `inventarioBackend`).

```powershell
# 1. Crear entorno virtual e instalar Locust
python -m venv .venv
.\.venv\Scripts\activate
pip install -r carga/requirements.txt
```

> [!TIP]
> **Si PowerShell bloquea `.\.venv\Scripts\activate`** ("la ejecución de scripts está deshabilitada"):
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```
> Escribe `S` y vuelve a ejecutar `.\.venv\Scripts\activate`.

> [!TIP]
> **Si Windows bloquea `locust.exe`** ("Una directiva de Control de aplicaciones bloqueó este archivo"):
> Usa siempre **`python -m locust ...`** (como en todos los comandos de esta guía).

*(En **macOS / Linux**, usa `Terminal`: `python3 -m venv .venv`, `source .venv/bin/activate`, `pip install -r carga/requirements.txt`).*

---

## Paso 2: Despertar Render (2 minutos antes de presentar)

**Dónde va:** en tu **Navegador** (Chrome / Edge / Safari).

1. Abre **`https://inventariobackend-0hjz.onrender.com/api/`**
2. Espera a que cargue la API navegable (si estaba dormido tarda 30–50 s).

---

## Paso 3: Cargar las credenciales de Render en la terminal

**Dónde va:** en la **misma ventana de PowerShell** donde activaste `(.venv)`.

```powershell
$env:SGIL_DOCENTE_USER = "docente@prueba.cl"
$env:SGIL_DOCENTE_PASS = "<clave_docente_render>"
$env:SGIL_ENCARGADO_USER = "encargado@prueba.cl"
$env:SGIL_ENCARGADO_PASS = "<clave_encargado_render>"
$env:SGIL_RECURSO_ID = "4"
$env:SGIL_SALA_ID = "1"
```

*(Reemplaza `<clave_docente_render>` y `<clave_encargado_render>` por las claves reales de Render; no se guardan en Git por seguridad).*

---

## Paso 4: Ejecutar la simulación de carga (lo que pida el docente)

### Opción A — Con interfaz web y gráficos en vivo (recomendada)

**Dónde va:** ejecuta **uno** de estos comandos en **PowerShell**:

```powershell
# C1 — Ver inventario (Docente: listar, buscar y paginar)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioVerInventario
```
```powershell
# C2 — Consultar disponibilidad (Docente: unidades libres y salas libres)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioDisponibilidad
```
```powershell
# C3 — Crear y cancelar reserva (Docente: POST + PATCH)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioReservas
```
```powershell
# C4 — Panel de alertas (Encargado: endpoint calculado más pesado)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioAlertas
```
```powershell
# C5 — Uso mixto (Docente: mezcla ponderada, el más completo)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioMixto
```
```powershell
# Todos los escenarios juntos (sin especificar clase al final)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com
```

**Dónde va ahora:** abre **`http://localhost:8089`** en tu **Navegador**:
1. **Number of users:** `10` *(si el docente pide subir en Render, máximo `25`)*.
2. **Ramp up:** `5`.
3. **Host:** déjalo en `https://inventariobackend-0hjz.onrender.com`.
4. Presiona **Start**.
5. Muéstrale las pestañas **`Statistics`** (RPS, promedio, `95%ile`, `% Fails`) y **`Charts`** (gráficos en tiempo real).
6. Para detener o cambiar de escenario: presiona **Stop** en el navegador, y `Ctrl + C` en PowerShell.

---

### Opción B — Por consola sin interfaz (`--headless`, 1 minuto automático)

**Dónde va:** en **PowerShell** (si el docente pide correrlo directo por terminal y guardar CSV en `carga/resultados/`):

```powershell
# C1 (10 o 25 usuarios)
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_c1 UsuarioVerInventario

# C2 (10 o 25 usuarios)
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_c2 UsuarioDisponibilidad

# C3 (10 o 25 usuarios)
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_c3 UsuarioReservas

# C4 (10 o 25 usuarios)
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_c4 UsuarioAlertas

# C5 (10 o 25 usuarios)
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_c5 UsuarioMixto
```
*(Si pide 25 usuarios, cambia `-u 10` por `-u 25`).*

---

## Paso 5: Si el docente pide correrlo en LOCAL (`http://127.0.0.1:8000`)

1. **Dónde va:** en **una primera ventana de PowerShell** (con el `venv` de Django y PostgreSQL corriendo):
   ```powershell
   python manage.py runserver
   ```
2. **Dónde va:** en **una segunda ventana de PowerShell** (con el `.venv` de Locust activado):
   ```powershell
   $env:SGIL_DOCENTE_PASS = "prueba123"
   $env:SGIL_ENCARGADO_PASS = "prueba123"
   $env:SGIL_RECURSO_ID = "1"
   $env:SGIL_SALA_ID = "1"

   python -m locust -f carga/locustfile.py --host=http://127.0.0.1:8000 UsuarioMixto
   ```
3. **Dónde va:** abre **`http://localhost:8089`** en el **Navegador** (en local puedes probar con `10`, `25` o `50` usuarios).

---

## Paso 6: Si el docente pide correr los tests unitarios de Reservas (Django)

**Dónde va:** en **PowerShell** (con el `venv` de Django y PostgreSQL corriendo, ver `docs/pruebas.md`):

```powershell
# Todos los 18 tests de reservas y disponibilidad
python manage.py test reservas

# Solo un test específico (ejemplo: no reservar más de lo disponible)
python manage.py test reservas.tests.TestsValidacionDisponibilidad.test_reservar_mas_de_lo_disponible_da_400

# Solo un test de /api/disponibilidad/
python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_con_reservas_descuenta_las_ocupadas
```

---

## Paso 7: Cómo demostrar veracidad y qué explicar en la defensa

- **Pruebas en vivo:** `Statistics` y `Charts` muestran las peticiones reales hacia Render y sus tiempos reales de respuesta (y en `Failures` quedan los códigos HTTP reales como `502` o `403` si se satura).
- **Resultados documentados:** en **`docs/pruebas-carga.md`** están las tablas con todas las corridas (local 10/25/50 y Render 10/25) sacadas de los archivos `*_stats.csv` en `carga/resultados/`.
- **Qué explicar en 30 segundos:**
  1. En `on_start()`, cada usuario simulado hace un único `POST /api/token/` y guarda `Authorization: Token <clave>` para el resto de sus peticiones.
  2. En **local** soportó hasta 50 usuarios con `0 %` de error (p95 ≤ 300 ms).
  3. En **Render** (plan gratuito de 0,1 CPU con 150 recursos reales), con **10 usuarios** todos los escenarios dieron **`0 %` de error**; con **25 usuarios**, el cuello de botella es la CPU durante los 25 logins simultáneos (hash PBKDF2) y `GET /api/alertas/` (C4) por recorrer los 150 recursos.
