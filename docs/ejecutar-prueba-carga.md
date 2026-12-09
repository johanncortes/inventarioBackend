# Cómo ejecutar las pruebas de carga (Locust) — Guía paso a paso

Guía rápida para descargar el repositorio y ejecutar en vivo la simulación de carga de **Martín (M5 / M6)** frente al docente usando `carga/locustfile.py`.

---

## 1. Preparar el entorno (una sola vez en el computador)

### Windows (PowerShell)

Dentro de la carpeta del repositorio (`inventarioBackend`):

```powershell
# 1. Crear el entorno virtual e instalar Locust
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
> No uses `locust ...`; ejecuta siempre **`python -m locust ...`** (como en los ejemplos de abajo).

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r carga/requirements.txt
```

---

## 2. Despertar Render (2 minutos antes de presentar)

El backend desplegado en el plan gratuito de Render se duerme por inactividad. Antes de lanzar Locust, abre en tu navegador:

- **`https://inventariobackend-0hjz.onrender.com/api/`**

Espera a que cargue la página de la API navegable (la primera carga puede demorar 30–50 segundos).

---

## 3. Configurar las credenciales por variables de entorno

En la misma terminal donde activaste `.venv`:

### Contra Render (`https://inventariobackend-0hjz.onrender.com`)

**PowerShell (Windows):**

```powershell
$env:SGIL_DOCENTE_USER = "docente@prueba.cl"
$env:SGIL_DOCENTE_PASS = "<clave_docente_render>"
$env:SGIL_ENCARGADO_USER = "encargado@prueba.cl"
$env:SGIL_ENCARGADO_PASS = "<clave_encargado_render>"
$env:SGIL_RECURSO_ID = "4"
$env:SGIL_SALA_ID = "1"
```

**CMD (Símbolo del sistema):**

```cmd
.venv\Scripts\activate.bat
set SGIL_DOCENTE_USER=docente@prueba.cl
set SGIL_DOCENTE_PASS=<clave_docente_render>
set SGIL_ENCARGADO_USER=encargado@prueba.cl
set SGIL_ENCARGADO_PASS=<clave_encargado_render>
set SGIL_RECURSO_ID=4
set SGIL_SALA_ID=1
```

**macOS / Linux:**

```bash
export SGIL_DOCENTE_USER="docente@prueba.cl"
export SGIL_DOCENTE_PASS="<clave_docente_render>"
export SGIL_ENCARGADO_USER="encargado@prueba.cl"
export SGIL_ENCARGADO_PASS="<clave_encargado_render>"
export SGIL_RECURSO_ID="4"
export SGIL_SALA_ID="1"
```

*(Por seguridad, las claves de Render no se guardan en el repositorio; reemplaza `<clave_...>` por las claves del equipo).*

---

## 4. Elegir el escenario que pida el docente

| Escenario | Clase en `locustfile.py` | Qué prueba | Rol |
|---|---|---|---|
| **C1** | `UsuarioVerInventario` | `GET /api/recursos/` (listado, `?search=`, `?page=2`) | Docente |
| **C2** | `UsuarioDisponibilidad` | `GET /api/disponibilidad/` | Docente |
| **C3** | `UsuarioReservas` | `POST /api/reservas/` + `PATCH` (crear y cancelar) | Docente |
| **C4** | `UsuarioAlertas` | `GET /api/alertas/` y `?tipo=reposicion` | Encargado |
| **C5** | `UsuarioMixto` | Mezcla con pesos (`@task(5)`, `@task(3)`, `@task(2)`, `@task(1)`) | Docente |

---

## 5. Ejecutar la prueba de carga

### Opción A — Interfaz web (recomendada para la presentación)

1. Lanza Locust copiando y pegando en PowerShell el comando del escenario que pida el docente:

   ```powershell
   # C1 — Ver inventario (Docente)
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioVerInventario

   # C2 — Consultar disponibilidad (Docente)
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioDisponibilidad

   # C3 — Crear y cancelar reserva (Docente)
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioReservas

   # C4 — Panel de alertas (Encargado)
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioAlertas

   # C5 — Uso mixto (Docente, el más completo)
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioMixto
   ```
2. Abre **`http://localhost:8089`** en el navegador.
3. Completa el formulario:
   - **Number of users:** `10` *(máximo `25` en Render gratuito)*
   - **Ramp up:** `5`
   - **Host:** `https://inventariobackend-0hjz.onrender.com`
4. Haz clic en **Start**.
5. Muestra en vivo al docente:
   - **Statistics:** peticiones por endpoint, `% Fails`, `Average (ms)`, `95%ile (ms)` y `Current RPS`.
   - **Charts:** gráficos en tiempo real de RPS, tiempos de respuesta y usuarios.
6. Presiona **Stop** arriba a la derecha al terminar (30–60 s) y `Ctrl + C` en la terminal para cerrar Locust.

### Opción B — Por consola (`--headless`)

```powershell
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m `
       --host=https://inventariobackend-0hjz.onrender.com `
       --csv carga/resultados/demo_render_10 UsuarioMixto
```

---

## 6. Si piden correrla en local (`http://127.0.0.1:8000`)

1. Levanta el backend local en otra terminal (ver sección 2.2 del `README.md`):
   ```powershell
   python manage.py runserver
   ```
2. En la terminal de Locust, usa la clave local (`prueba123`) y apunta a `http://127.0.0.1:8000`:
   ```powershell
   $env:SGIL_DOCENTE_PASS = "prueba123"
   $env:SGIL_ENCARGADO_PASS = "prueba123"
   $env:SGIL_RECURSO_ID = "1"
   $env:SGIL_SALA_ID = "1"

   python -m locust -f carga/locustfile.py --host=http://127.0.0.1:8000 UsuarioMixto
   ```

---

## 7. Cómo respaldar la veracidad de los resultados

- **En vivo:** las pestañas `Statistics` y `Charts` muestran tráfico HTTP real contra Render (y en `Failures` se registran códigos HTTP reales como `502` o `403` si el servidor se satura).
- **CSV de respaldo:** las corridas headless guardan los archivos `*_stats.csv` y `*_failures.csv` en `carga/resultados/` (ignorados por `.gitignore`). Los valores de `docs/pruebas-carga.md` salen directamente de la fila `Aggregated` de esos CSV.
- **Explicación clave:** en `on_start()`, cada usuario simulado pide su token una sola vez (`POST /api/token/`, hash PBKDF2) y lo envía en `Authorization: Token <clave>` para las tareas siguientes. Con 10 usuarios en Render todas las pruebas dan `0 %` de error; con 25 usuarios el cuello de botella es la CPU gratuita (0,1 CPU) durante los logins simultáneos y `/api/alertas/` (C4) por recorrer los 150 recursos.
