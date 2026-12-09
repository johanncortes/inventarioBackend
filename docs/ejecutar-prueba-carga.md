# Guía paso a paso — Pruebas de carga en Render (Martín)

Guía directa para descargar el repositorio y mostrarle en vivo al docente la simulación de carga contra **Render** (`https://inventariobackend-0hjz.onrender.com`). No requiere PostgreSQL ni levantar Django en local.

---

## Paso 1: Instalar Locust (una sola vez en el computador)

**Dónde va:** en **PowerShell** (dentro de la carpeta `inventarioBackend`).

```powershell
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

---

## Paso 2: Despertar Render (2 minutos antes de presentar)

**Dónde va:** en tu **Navegador**.

1. Abre **`https://inventariobackend-0hjz.onrender.com/api/`**
2. Espera a que cargue la API navegable (si estaba dormido tarda 30–50 segundos).

---

## Paso 3: Cargar las credenciales de Render

**Dónde va:** en la **misma ventana de PowerShell** donde activaste `(.venv)`.

```powershell
$env:SGIL_DOCENTE_USER = "docente@prueba.cl"
$env:SGIL_DOCENTE_PASS = "<clave_docente_render>"
$env:SGIL_ENCARGADO_USER = "encargado@prueba.cl"
$env:SGIL_ENCARGADO_PASS = "<clave_encargado_render>"
$env:SGIL_RECURSO_ID = "4"
$env:SGIL_SALA_ID = "1"
```

*(Reemplaza `<clave_docente_render>` y `<clave_encargado_render>` por las claves de Render).*

---

## Paso 4: Lanzar la simulación contra Render

### Opción A — Interfaz web con gráficos en vivo (recomendada)

**Dónde va:** copia y pega **uno** de estos comandos en **PowerShell** según lo que pida el docente:

```powershell
# C1 — Ver inventario (Docente: listar, buscar y paginar)
python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioVerInventario
```
```powershell
# C2 — Consultar disponibilidad (Docente: unidades y salas libres)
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

**Dónde va ahora:** abre **`http://localhost:8089`** en tu **Navegador**:
1. **Number of users:** `10` *(máximo `25` en Render gratuito)*.
2. **Ramp up:** `5`.
3. **Host:** `https://inventariobackend-0hjz.onrender.com` (déjalo igual).
4. Presiona **Start**.
5. Muéstrale al docente durante 30–60 segundos:
   - **`Statistics`:** peticiones reales por endpoint, `% Fails` (`0%` con 10 usuarios), `Average (ms)`, `95%ile (ms)` y `Current RPS`.
   - **`Charts`:** gráficos en tiempo real de RPS, tiempos de respuesta y usuarios activos.

---

### Opción B — Por consola sin interfaz (`--headless`, 1 minuto automático)

**Dónde va:** en **PowerShell** (cambia el nombre de la clase al final si pide otro escenario, o `-u 25` si pide 25 usuarios):

```powershell
python -m locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/demo_render UsuarioMixto
```

---

## Paso 5: Cómo cambiar usuarios o cambiar de escenario en vivo

### Si solo te pide cambiar la cantidad de usuarios (ej. subir de `10` a `25`)
**Dónde va:** solo en el **Navegador** (`http://localhost:8089`):
1. Arriba a la derecha haz clic en **Edit** (o **Stop** → **New test**).
2. Cambia **Number of users** a `25` y presiona **Start**.

### Si te pide cambiar a otro escenario (ej. pasar de `UsuarioMixto` a `UsuarioAlertas`)
1. **Navegador (`http://localhost:8089`):** presiona **Stop** arriba a la derecha.
2. **PowerShell:** haz clic en la terminal y presiona **`Ctrl + C`** hasta que vuelva `(.venv) PS C:\...>`.
3. **PowerShell:** pega el comando del nuevo escenario *(no necesitas volver a activar `.venv` ni volver a cargar las `$env:SGIL_...`)*:
   ```powershell
   python -m locust -f carga/locustfile.py --host=https://inventariobackend-0hjz.onrender.com UsuarioAlertas
   ```
4. **Navegador:** recarga **`http://localhost:8089`** (`F5`), pon `10` usuarios y `5` en Ramp up, y presiona **Start**.

---

## Paso 6: Cómo respaldar la veracidad y qué explicar en la defensa

- **Evidencia en vivo:** `Statistics` y `Charts` muestran tráfico HTTP real saliendo hacia Render; la pestaña `Failures` registra códigos reales del servidor (como `502` o `403` si se satura con 25 usuarios).
- **Resultados documentados:** `docs/pruebas-carga.md` contiene todas las corridas ya medidas en Render (10 y 25 usuarios) y local (10, 25 y 50 usuarios), obtenidas directamente de los CSV en `carga/resultados/`.
- **Resumen para decir en 30 segundos:**
  1. En `on_start()`, cada usuario simulado pide su token una sola vez (`POST /api/token/`, hash PBKDF2) y lo guarda en `Authorization: Token <clave>`.
  2. En Render gratuito (0,1 CPU, con 150 recursos reales cargados), con **10 usuarios** todos los escenarios dan **`0 %` de error** y promedios bajo 900 ms.
  3. Con **25 usuarios**, el cuello de botella es la CPU durante los 25 logins simultáneos y `GET /api/alertas/` (`C4`, promedio ~3,7 s) por recorrer los 150 recursos.
