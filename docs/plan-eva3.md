# Plan EVA3 — SGIL Full Stack (conectar, probar, desplegar y medir carga)

Va en `docs/plan-eva3.md` de **los dos repos** (front y back). Leerlo antes de cualquier cambio de esta etapa.
Fuentes: `EVA3_Instrucciones_y_Pauta.docx`, Clases 17, 18 y 19.

## 1. Qué pide la pauta (resumen)

| Criterio | % | Qué hay que tener |
|---|---|---|
| Funcionalidad | 15 | Lo mismo de la EVA1 y la EVA2, ahora conectado y sin errores |
| Conexión front-back | 15 | **CORS** con `django-cors-headers`, URL de la API en **`VITE_API_URL`** (nunca escrita en el código), datos reales por `fetch` |
| Testing | 15 | **TestCase** de Django (back) y **Jest + React Testing Library** (front), documentados; el profe elige cuál correr en vivo |
| Despliegue | 15 | Back y front en servicios gratuitos, URL pública, funcionando igual que en local |
| Prueba de carga | 5 | **Conjunto** de escenarios con Locust, con resultados guardados (usuarios, tiempo de respuesta, tasa de error); el profe elige cuál correr |
| GitHub | 10 | `main` funcional en ambos repos; **mínimo 6 commits propios e incrementales por persona** en esta unidad |
| Defensa oral | 25 | Cualquiera debe poder explicar cualquier parte (front, back y conexión) |

La demo se hace **desde la URL pública**, no desde localhost. Los tests se corren en vivo desde el computador de cada uno.

## 2. Decisiones técnicas

- **Base de datos: PostgreSQL** en local y en producción (antes MySQL). El ORM no cambia: modelos, vistas y migraciones siguen igual.
  - Local: Postgres.app (macOS) o el instalador oficial con pgAdmin (Windows). Base `sgil_db`, usuario `sgil`, clave `sgil123`.
  - Los datos no se migran desde MySQL: se cargan con `loaddata` (fixtures) y con la **carga masiva del Excel** (sección 4).
- **Configuración por variables de entorno** en `settings.py` (`os.environ.get(...)` con valores por defecto solo para local):
  `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`.
- **Paquetes nuevos del back** (acordados por el grupo): `django-cors-headers`, `psycopg[binary]`, `dj-database-url`, `gunicorn`, `whitenoise`.
  Locust va **aparte**, en `carga/requirements.txt` (no se despliega).
- **Front:** `src/services/config.ts` lee `import.meta.env.VITE_API_URL` (único lugar). `src/services/api.ts` tiene `pedirApi(ruta, metodo, cuerpo)`, que agrega `Authorization: Token <clave>` y maneja errores.
  Todos los servicios usan `pedirApi`. Al final se elimina Firebase.
  Archivos: `.env` (no se sube; agregarlo a `.gitignore`) y `.env.example` (sí se sube).
- **Login:** `POST /api/token/` (username = correo) → token en `localStorage` → `GET /api/usuarios/yo/` para el rol.
- **Adaptadores:** cada servicio convierte el JSON snake_case del back al tipo del front (`convertirRecurso`, `convertirReserva`…). Los componentes no se tocan.
- **Lógica en el back:** cantidades, historial, alertas y disponibilidad las calcula Django. El front deja de calcularlas y vuelve a pedir el dato después de un POST.
- **Despliegue:** back en **Render** (web service con `gunicorn sgil.wsgi`) + PostgreSQL gestionado; front en **Vercel** con `VITE_API_URL` apuntando a Render.
  - Vercel necesita `vercel.json` con un *rewrite* a `index.html`, o React Router da 404 al recargar una ruta.
  - Revisar en el panel cuánto dura la base gratuita de Render. Si vence antes de la EVA3, usar Neon (Postgres gratuito) y pasar su `DATABASE_URL`.
  - Render gratuito se duerme por inactividad: abrir la URL del back unos minutos antes de la demo.

## 3. Endpoints que usa el front

`/api/token/`, `/api/usuarios/yo/`, `/api/usuarios/`, `/api/categorias/`, `/api/torres/`, `/api/salas/`, `/api/recursos/`, `/api/unidades/`, `/api/movimientos/`, `/api/reservas/`, `/api/disponibilidad/`, `/api/incidencias/`, `/api/alertas/` y el nuevo `/api/recursos/importar/`.

Paginación: el back entrega páginas de 18 (eran 9 hasta la EVA3; el front pagina en memoria de a 12, así que el tamaño del back solo cambia cuántas peticiones se hacen). Los `cargar*()` del front siguen el campo `next` hasta traer todo, porque el front filtra y pagina en memoria.

## 4. Carga masiva del Excel (`InventarioIng2026LabB206.xlsx`)

- La planilla tiene unos 143 recursos, 13 categorías propias (MECANICA, BALANZAS, ONDA, OPTICA Y CALOR…) y ubicación por sala marcada con "x" (B-206, B-302). Unos 96 recursos traen n° de serie.
- **El front ya la lee** (`planillaExcel.ts`, `columnasPlanilla.ts`, `revisionPlanilla.ts`, HU-16). No se reescribe: solo cambia dónde se guarda.
- Flujo:
  1. El front lee y revisa la planilla (sin cambios).
  2. Crea en el back las categorías, torres y salas que falten (`POST` a sus endpoints).
  3. Envía los recursos **por tandas** (`RECURSOS_POR_TANDA = 9`) a **`POST /api/recursos/importar/`**.
- `POST /api/recursos/importar/` (nuevo, `APIView`, solo encargado): recibe una lista de recursos con sus unidades. Los crea dentro de `transaction.atomic()` (o se guarda la tanda entera o nada) y responde `201` con cuántos creó, o `400` con los errores por fila.
  ¿Por qué un endpoint y no un POST por recurso? Así son unas 16 peticiones en vez de más de 250 (recursos + unidades) contra un servidor gratuito lento, y una tanda nunca queda guardada a medias.
- El `.xlsx` **no se sube a Git** (`.gitignore` ya lo excluye: son datos institucionales). Los tests usan 2 o 3 filas inventadas.
- En producción, la carga se hace desde la URL pública, entrando como encargado (sirve como parte de la demo).

## 5. Tareas por integrante

Regla: **una tarea = una rama = un PR = uno o más commits pequeños**. Cada uno toca solo su área (como en la EVA2) y revisa al menos un PR de otro, para la defensa.

### Johann — base, inventario, usuarios, importación y despliegue

| ID | Repo | Tarea |
|---|---|---|
| J1 | back | `settings.py` con variables de entorno + `.env.example`; DEBUG, SECRET_KEY y ALLOWED_HOSTS fuera del código |
| J2 | back | Cambio a PostgreSQL (`dj-database-url`, `psycopg`) + `requirements.txt` + README "cómo levantar con Postgres" |
| J3 | back | CORS (`corsheaders` en INSTALLED_APPS y MIDDLEWARE antes de CommonMiddleware, `CORS_ALLOWED_ORIGINS` desde variable de entorno) |
| J4 | back | `POST /api/recursos/importar/` + tests (encargado 201, docente 403, fila mala 400 sin guardar nada) |
| J5 | back | Tests de inventario y usuarios (token, `/yo/`, permisos por rol, crear recurso, movimiento que cambia cantidades) |
| J6 | front | `config.ts` + `api.ts` + `.env.example` + `.gitignore` |
| J7 | front | Login y logout con token (`authService.ts`, `ContextoUsuario`) |
| J8 | front | Servicios de configuración, recursos, unidades, movimientos e historial |
| J9 | front | Servicio de usuarios + importación del Excel contra `/api/recursos/importar/` |
| J10 | front | Configurar Jest + RTL para Vite/TS (`jest.config`, jsdom, mock de `config.ts` y de los `.css`) + primer test |
| J11 | ambos | Despliegue: Render + Postgres (build: `pip install`, `collectstatic`, `migrate`; start: `gunicorn`), `loaddata`, Vercel + `vercel.json`, CORS con la URL real |
| J12 | front | Quitar Firebase (`firebase.ts`, `cargaDatos.ts`, dependencia del `package.json`) |

### Martín — reservas + pruebas de carga

| ID | Repo | Tarea |
|---|---|---|
| M1 | back | Tests de reservas: sin sesión 403, docente crea 201, docente no ve reservas ajenas, no se puede reservar más de lo disponible, cancelar |
| M2 | back | Test de `/api/disponibilidad/` |
| M3 | front | `reservasService.ts` contra `/api/reservas/` y `/api/disponibilidad/` (después de J6 y J7) |
| M4 | front | Tests Jest de reservas (función de `utils/disponibilidad.ts` o `estadoReserva.ts` + componente con `fetch` mockeado) |
| M5 | back | `carga/locustfile.py` + `carga/requirements.txt`: el usuario simulado pide su token en `on_start` |
| M6 | back | Escenarios y resultados en `docs/pruebas-carga.md` (ver sección 7) |

### Diego — incidencias y alertas + documentación de tests

| ID | Repo | Tarea |
|---|---|---|
| D1 | back | Tests de incidencias: registrar 201, nace pendiente, docente no puede cambiar el estado, departamento solo lee |
| D2 | back | Tests de `/api/alertas/` (recurso bajo stock mínimo aparece; tipo inexistente → 400) |
| D3 | front | `incidenciasService.ts` y alertas contra el back (después de J6 y J7) |
| D4 | front | Tests Jest de incidencias y alertas (`utils/alertas.ts` + `TarjetaAlerta` o `FormularioIncidencia`) |
| D5 | front | Tests Jest de utils comunes (`paginacion.ts`, `filtrosInventario.ts`, `fechas.ts`) |
| D6 | ambos | `docs/pruebas.md`: tabla de todos los tests (archivo, qué prueba, comando para correrlo solo) |

Cada uno llega a 6 commits o más sin juntar trabajo en uno solo.

## 6. Orden y dependencias

1. **Ya (sin esperar a nadie):** Johann J1–J3. Martín y Diego instalan PostgreSQL y escriben M1/M2 y D1/D2 (los tests de Django crean su propia base de prueba).
2. Cuando J1–J3 estén en `main`: todos hacen `pip install -r requirements.txt`, `migrate` y `loaddata` en su Postgres local.
3. Johann J6–J7 → recién ahí Martín (M3) y Diego (D3) conectan sus servicios del front.
4. Johann J10 (Jest configurado) → M4, D4, D5.
5. J4 + J9 (importación) y M5 (Locust local) en paralelo.
6. J11 despliegue → M6 corre los escenarios también contra Render (con pocos usuarios) → J12 quitar Firebase.
7. Ensayo completo: demo desde la URL pública, correr cualquier test y cualquier escenario de carga.

## 7. Pruebas de carga (Locust) — escenarios mínimos

| # | Escenario | Endpoint(s) | Rol |
|---|---|---|---|
| C1 | Ver inventario | `GET /api/recursos/` (con `?search=` y `?page=`) | docente |
| C2 | Consultar disponibilidad | `GET /api/disponibilidad/` | docente |
| C3 | Crear y cancelar reserva | `POST /api/reservas/` + `PATCH` | docente |
| C4 | Panel de alertas (calculado, el más pesado) | `GET /api/alertas/` | encargado |
| C5 | Uso mixto (los anteriores con distintos pesos `@task(n)`) | todos | mixto |

- Cada escenario se corre con 10, 25 y 50 usuarios, primero en local y después en Render (máximo 25).
  Comando: `locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --csv carga/resultados/c1_25`.
- En `docs/pruebas-carga.md` va, por cada corrida: usuarios, RPS, tiempo promedio y p95, % de error y una conclusión (cuello de botella si lo hay).

## 8. Usuarios de prueba

`encargado@prueba.cl`, `docente@prueba.cl`, `departamento@prueba.cl` — contraseña `prueba123` (fixtures). En producción, cambiar la contraseña del encargado.
