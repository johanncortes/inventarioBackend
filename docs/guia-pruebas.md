# Guía de pruebas del back — comandos listos para correr

Todas las pruebas del back del SGIL en un solo lugar, en el orden en que conviene hacerlas, con cada comando listo para copiar y pegar.

| Parte | Tipo de prueba | Cantidad | ¿Necesita `runserver`? |
|---|---|---|---|
| [0](#0-preparación-una-sola-vez) | Preparación | — | No |
| [1](#1-revisión-del-proyecto) | Revisión del proyecto (`check`) | 1 | No |
| [2](#2-pruebas-automáticas-django-testcase) | Pruebas automáticas (unitarias y de integración de la API) | 75 | No |
| [3](#3-pruebas-manuales-de-errores-con-put-curl) | Pruebas manuales de errores con PUT (`curl`) | 40 | Sí |
| [4](#4-pruebas-de-carga-locust) | Pruebas de carga (Locust) | 5 escenarios | Sí |

El detalle de cada test (qué prueba y qué HU, RF o CA cubre) está en [pruebas.md](pruebas.md). Las 40 pruebas PUT, explicadas una por una, están en [pruebas-put.md](pruebas-put.md), y los resultados de las pruebas de carga, en [pruebas-carga.md](pruebas-carga.md).

> Última corrida completa (09-12-2026, Windows 11, PostgreSQL local): **75 tests OK en 9 s**, **40 de 40 PUT con el código esperado** y Locust **sin errores**.

---

## 0. Preparación (una sola vez)

Todos los comandos se escriben **dentro de la carpeta `inventarioBackend`**.

```bash
# 1. Activar el entorno virtual
venv\Scripts\activate          # Windows (PowerShell o CMD)
source venv/Scripts/activate   # Windows (Git Bash)
source venv/bin/activate       # macOS

# 2. Instalar las dependencias del back (si no se han instalado)
pip install -r requirements.txt

# 3. Instalar Locust (solo para la parte 4)
pip install -r carga/requirements.txt
```

Además:

- PostgreSQL tiene que estar corriendo en `127.0.0.1:5432`.
- La base `sgil_db` y el usuario `sgil` se crean con `bd/crear_bd.sql` (README, sección 2.1). Ese script le da al usuario `sgil` el permiso **CREATEDB**, que hace falta para la parte 2.

---

## 1. Revisión del proyecto

Revisa la configuración, los modelos y las URLs sin levantar el servidor. Tiene que terminar con `System check identified no issues (0 silenced).`

```bash
python manage.py check
```

---

## 2. Pruebas automáticas (Django TestCase)

- Cada corrida crea una base vacía `test_sgil_db`, la llena con los datos de cada test y la borra al terminar. **No toca `sgil_db`** y no hace falta `runserver` ni `loaddata`.
- Al terminar debe aparecer `Ran N tests` y `OK`. Si algo falla, aparece `FAILED` con el nombre del test.
- `--noinput` borra sin preguntar una `test_sgil_db` que haya quedado de una corrida cortada.

### 2.1 Todo de una vez

```bash
python manage.py test --noinput
```

Resultado esperado: `Found 75 test(s).` … `Ran 75 tests` … `OK`.

Con `-v 2` se ve el nombre de cada test y si pasó (`... ok`):

```bash
python manage.py test --noinput -v 2
```

### 2.2 Los 4 tests para la demo

```bash
# Permisos por rol: el docente recibe 403 y el estado no cambia (RNF-03)
python manage.py test incidencias.tests.EstadoIncidenciaTests.test_docente_no_puede_cambiar_el_estado_403

# Regla de negocio: la incidencia nace "pendiente" aunque el POST diga otra cosa (HU-10)
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_nace_pendiente_aunque_manden_otro_estado

# Alertas calculadas: al reponer los guantes la alerta desaparece sola (CA-05.3)
python manage.py test incidencias.tests.AlertasTests.test_alerta_de_reposicion_desaparece_al_reponer

# Importación del Excel: una fila mala → 400 y no se guarda ninguna (HU-16)
python manage.py test inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada
```

### 2.3 Por app

```bash
python manage.py test usuarios      # 11 tests
python manage.py test inventario    # 24 tests
python manage.py test reservas      # 18 tests
python manage.py test incidencias   # 22 tests
```

### 2.4 Por clase

```bash
# usuarios
python manage.py test usuarios.tests.TokenTests
python manage.py test usuarios.tests.YoTests
python manage.py test usuarios.tests.PermisosUsuariosTests

# inventario
python manage.py test inventario.tests.ImportarRecursosTests
python manage.py test inventario.tests.CrearRecursoTests
python manage.py test inventario.tests.BusquedaSinTildesTests
python manage.py test inventario.tests.MovimientoTests
python manage.py test inventario.tests.AjusteInventarioTests
python manage.py test inventario.tests.CambioUbicacionTests

# reservas
python manage.py test reservas.tests.TestsReservasSinSesion
python manage.py test reservas.tests.TestsDocenteCreaReserva
python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas
python manage.py test reservas.tests.TestsValidacionDisponibilidad
python manage.py test reservas.tests.TestsCancelarReserva
python manage.py test reservas.tests.TestsDisponibilidadSinSesion
python manage.py test reservas.tests.TestsDisponibilidadParametros
python manage.py test reservas.tests.TestsDisponibilidadCalculo

# incidencias
python manage.py test incidencias.tests.RegistrarIncidenciaTests
python manage.py test incidencias.tests.EstadoIncidenciaTests
python manage.py test incidencias.tests.DepartamentoIncidenciasTests
python manage.py test incidencias.tests.AlertasTests
python manage.py test incidencias.tests.PermisosAlertasTests
```

### 2.5 Cada test por separado (los 75)

El formato es `app.tests.Clase.metodo`. El comentario dice qué debe pasar.

#### usuarios (11)

```bash
# --- TokenTests: POST /api/token/ (login) ---
# Clave correcta → 200 y entrega el token
python manage.py test usuarios.tests.TokenTests.test_login_correcto_entrega_el_token
# Clave incorrecta → 400 sin token
python manage.py test usuarios.tests.TokenTests.test_clave_mala_no_entrega_token
# Usuario desactivado → 400
python manage.py test usuarios.tests.TokenTests.test_usuario_desactivado_no_entrega_token

# --- YoTests: GET /api/usuarios/yo/ ---
# Devuelve rol, correo y nombre del docente (sin contraseña)
python manage.py test usuarios.tests.YoTests.test_yo_devuelve_el_rol_del_docente
# Devuelve el rol "encargado"
python manage.py test usuarios.tests.YoTests.test_yo_devuelve_el_rol_del_encargado
# Sin token → 403
python manage.py test usuarios.tests.YoTests.test_yo_sin_token_403

# --- PermisosUsuariosTests: /api/usuarios/ (solo el encargado) ---
# El encargado lista usuarios → 200
python manage.py test usuarios.tests.PermisosUsuariosTests.test_encargado_lista_usuarios
# El encargado crea un usuario con su perfil y la clave encriptada → 201
python manage.py test usuarios.tests.PermisosUsuariosTests.test_encargado_crea_usuario_201
# El docente no lista ni crea → 403
python manage.py test usuarios.tests.PermisosUsuariosTests.test_docente_no_lista_ni_crea_usuarios_403
# El departamento no lista ni crea → 403
python manage.py test usuarios.tests.PermisosUsuariosTests.test_departamento_no_lista_ni_crea_usuarios_403
# Sin sesión → 403
python manage.py test usuarios.tests.PermisosUsuariosTests.test_sin_sesion_403
```

#### inventario (24)

```bash
# --- ImportarRecursosTests: POST /api/recursos/importar/ (carga del Excel) ---
# El encargado importa la tanda → 201
python manage.py test inventario.tests.ImportarRecursosTests.test_encargado_importa_la_tanda_201
# El docente no importa → 403
python manage.py test inventario.tests.ImportarRecursosTests.test_docente_no_puede_importar_403
# Sin sesión → 403
python manage.py test inventario.tests.ImportarRecursosTests.test_sin_sesion_403
# Una fila mala → 400 y no se guarda ninguna
python manage.py test inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada
# Acepta nombres de 338 caracteres como los de la planilla
python manage.py test inventario.tests.ImportarRecursosTests.test_acepta_nombres_largos_de_la_planilla
# Sin lista de recursos (o vacía) → 400
python manage.py test inventario.tests.ImportarRecursosTests.test_sin_lista_de_recursos_da_400

# --- CrearRecursoTests: POST /api/recursos/ ---
# El encargado crea y se arma solo el código de ubicación → 201
python manage.py test inventario.tests.CrearRecursoTests.test_encargado_crea_recurso_201
# El docente no crea → 403
python manage.py test inventario.tests.CrearRecursoTests.test_docente_no_crea_recurso_403

# --- BusquedaSinTildesTests: GET /api/recursos/?search= ---
# "multimetro" encuentra "Multímetro"
python manage.py test inventario.tests.BusquedaSinTildesTests.test_sin_tilde_encuentra_el_nombre_con_tilde
# "MULTÍMETRO" también encuentra
python manage.py test inventario.tests.BusquedaSinTildesTests.test_con_tilde_y_mayusculas_tambien_encuentra
# Busca por número de serie de una unidad
python manage.py test inventario.tests.BusquedaSinTildesTests.test_busca_por_numero_de_serie_de_una_unidad
# Texto que no existe → lista vacía
python manage.py test inventario.tests.BusquedaSinTildesTests.test_texto_que_no_existe_no_encuentra_nada

# --- MovimientoTests: POST /api/movimientos/ ---
# Cambio de estado: 3 guantes de Disponible a Dañado
python manage.py test inventario.tests.MovimientoTests.test_cambio_de_estado_pasa_cantidad_de_disponible_a_danado
# Entrada por reposición suma a disponible
python manage.py test inventario.tests.MovimientoTests.test_entrada_suma_a_disponible
# Cambio de estado de una unidad con n° de serie
python manage.py test inventario.tests.MovimientoTests.test_cambio_de_estado_de_una_unidad_con_numero_de_serie
# Mover más de lo que hay → 400 y nada cambia
python manage.py test inventario.tests.MovimientoTests.test_no_se_mueven_mas_unidades_de_las_que_hay_400

# --- AjusteInventarioTests: POST /api/movimientos/ con tipo "ajuste" ---
# El ajuste fija las cantidades y queda en el historial
python manage.py test inventario.tests.AjusteInventarioTests.test_ajuste_fija_las_cantidades_y_queda_en_el_historial
# Sin motivo → 400
python manage.py test inventario.tests.AjusteInventarioTests.test_sin_motivo_da_400_y_no_cambia_nada
# Falta una cantidad → 400
python manage.py test inventario.tests.AjusteInventarioTests.test_si_falta_una_cantidad_da_400
# Cantidades iguales a las actuales → 400
python manage.py test inventario.tests.AjusteInventarioTests.test_cantidades_iguales_a_las_actuales_da_400
# Recurso con n° de serie no se ajusta → 400
python manage.py test inventario.tests.AjusteInventarioTests.test_recurso_con_numero_de_serie_no_se_ajusta_400
# El docente no ajusta → 403
python manage.py test inventario.tests.AjusteInventarioTests.test_docente_no_puede_ajustar_403

# --- CambioUbicacionTests: PATCH /api/recursos/{id}/ ---
# Cambiar la sala deja el cambio y su motivo en el historial
python manage.py test inventario.tests.CambioUbicacionTests.test_cambio_de_ubicacion_queda_con_su_motivo
# Sin cambiar la sala no queda registro
python manage.py test inventario.tests.CambioUbicacionTests.test_sin_cambiar_la_sala_no_queda_registro
```

#### reservas (18)

```bash
# --- TestsReservasSinSesion ---
# GET /api/reservas/ sin sesión → 403
python manage.py test reservas.tests.TestsReservasSinSesion.test_listar_reservas_sin_sesion_da_403
# POST /api/reservas/ sin sesión → 403
python manage.py test reservas.tests.TestsReservasSinSesion.test_crear_reserva_sin_sesion_da_403

# --- TestsDocenteCreaReserva ---
# El docente crea una reserva válida → 201
python manage.py test reservas.tests.TestsDocenteCreaReserva.test_docente_crea_reserva_da_201
# Sin fecha → 400
python manage.py test reservas.tests.TestsDocenteCreaReserva.test_docente_no_puede_reservar_sin_fecha

# --- TestsDocenteSoloVeSusReservas ---
# Un docente no ve las reservas de otro
python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas.test_docente2_no_ve_reserva_de_docente1
# El encargado ve todas
python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas.test_encargado_ve_todas_las_reservas

# --- TestsValidacionDisponibilidad ---
# Reservar más de lo disponible → 400
python manage.py test reservas.tests.TestsValidacionDisponibilidad.test_reservar_mas_de_lo_disponible_da_400
# Reservar justo lo disponible → 201
python manage.py test reservas.tests.TestsValidacionDisponibilidad.test_reservar_lo_disponible_exacto_da_201

# --- TestsCancelarReserva ---
# Cancelar la reserva propia → 200
python manage.py test reservas.tests.TestsCancelarReserva.test_cancelar_reserva_propia_da_200
# Cancelar la de otro docente → 404
python manage.py test reservas.tests.TestsCancelarReserva.test_docente2_no_puede_cancelar_reserva_ajena

# --- TestsDisponibilidadSinSesion ---
# GET /api/disponibilidad/ sin sesión → 403
python manage.py test reservas.tests.TestsDisponibilidadSinSesion.test_disponibilidad_sin_sesion_da_403

# --- TestsDisponibilidadParametros ---
# Sin parámetros → 400 con los 4 errores
python manage.py test reservas.tests.TestsDisponibilidadParametros.test_sin_parametros_da_400
# Recurso que no existe → 404
python manage.py test reservas.tests.TestsDisponibilidadParametros.test_recurso_inexistente_da_404
# hora_fin antes de hora_inicio → 400
python manage.py test reservas.tests.TestsDisponibilidadParametros.test_hora_fin_antes_de_inicio_da_400

# --- TestsDisponibilidadCalculo ---
# Sin reservas, disponibles = cantidad_disponible
python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_sin_reservas_devuelve_total_disponible
# Con 7 reservadas, disponibles = 10 - 7 = 3
python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_con_reservas_descuenta_las_ocupadas
# La respuesta trae salas_libres
python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_devuelve_salas_libres
# Una sala ocupada no aparece en salas_libres
python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_sala_ocupada_no_aparece_en_salas_libres
```

#### incidencias (22)

```bash
# --- RegistrarIncidenciaTests: POST /api/incidencias/ ---
# El encargado registra → 201 con nombres del recurso, unidad y docente
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_encargado_registra_incidencia_201
# Nace "pendiente" aunque manden otro estado
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_nace_pendiente_aunque_manden_otro_estado
# La fecha y quién la registra los pone el sistema
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_guarda_sola_la_fecha_y_quien_la_registra
# Registrar no cambia el estado de la unidad
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_registrar_no_cambia_el_estado_de_la_unidad
# El docente no registra → 403
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_docente_no_registra_incidencia_403
# Sin sesión → 403
python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_sin_sesion_403

# --- EstadoIncidenciaTests: PATCH /api/incidencias/{id}/ ---
# El docente no cambia el estado → 403
python manage.py test incidencias.tests.EstadoIncidenciaTests.test_docente_no_puede_cambiar_el_estado_403
# El encargado avanza de pendiente a en revisión → 200
python manage.py test incidencias.tests.EstadoIncidenciaTests.test_encargado_avanza_de_pendiente_a_en_revision_200
# No se puede retroceder el estado → 400
python manage.py test incidencias.tests.EstadoIncidenciaTests.test_no_se_puede_retroceder_el_estado_400

# --- DepartamentoIncidenciasTests: el departamento solo lee ---
# Lista y ve el detalle → 200
python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_lista_y_ve_incidencias_200
# No registra → 403
python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_no_registra_incidencia_403
# No cambia el estado → 403
python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_no_cambia_el_estado_403

# --- AlertasTests: GET /api/alertas/ ---
# Insumo bajo el stock mínimo aparece en reposición
python manage.py test incidencias.tests.AlertasTests.test_insumo_bajo_el_stock_minimo_aparece
# Insumo sobre el stock mínimo no aparece
python manage.py test incidencias.tests.AlertasTests.test_insumo_sobre_el_stock_minimo_no_aparece
# Recurso sin stock mínimo no genera reposición
python manage.py test incidencias.tests.AlertasTests.test_recurso_sin_stock_minimo_no_genera_reposicion
# Unidad dañada y en mantención generan su alerta
python manage.py test incidencias.tests.AlertasTests.test_unidad_danada_y_en_mantencion_generan_su_alerta
# Sin filtro salen las 3 alertas
python manage.py test incidencias.tests.AlertasTests.test_sin_filtro_cuenta_todas_las_alertas
# Al reponer, la alerta desaparece sola
python manage.py test incidencias.tests.AlertasTests.test_alerta_de_reposicion_desaparece_al_reponer
# ?tipo= mal escrito → 400
python manage.py test incidencias.tests.AlertasTests.test_tipo_inexistente_400

# --- PermisosAlertasTests: /api/alertas/ por rol ---
# El departamento ve las alertas → 200
python manage.py test incidencias.tests.PermisosAlertasTests.test_departamento_ve_las_alertas_200
# El docente no las ve → 403
python manage.py test incidencias.tests.PermisosAlertasTests.test_docente_no_ve_las_alertas_403
# Sin sesión → 403
python manage.py test incidencias.tests.PermisosAlertasTests.test_sin_sesion_403
```

---

## 3. Pruebas manuales de errores con PUT (`curl`)

Se manda un PUT con **un solo dato malo** (o con un usuario sin permiso) y se revisa que la API lo rechace con el código y el mensaje correctos. **Si alguna responde 200, el control no funciona** (y además se guardó el cambio).

Los comandos son para **Git Bash** (Windows) o la **Terminal** (macOS). En PowerShell no funcionan tal cual, porque ahí `curl` es otro programa.

### 3.1 Preparar los datos y el servidor

Los IDs de las pruebas son los de los fixtures, así que la base tiene que estar recién cargada. **Esto borra lo que haya en `sgil_db`.**

```bash
# Terminal 1 (con el venv activado)
psql -U postgres -f bd/crear_bd.sql
python manage.py migrate
python manage.py loaddata usuarios inventario reservas incidencias
python manage.py runserver
```

Deja el servidor corriendo y abre **otra** terminal (Git Bash o Terminal de macOS) para lo que sigue.

> Las reservas de los fixtures son del 09 y 10-12-2026. Después de esas fechas, las pruebas 4.2 a 4.8 siguen respondiendo 400, pero por "fecha pasada" en vez del error que se busca. En ese caso hay que cambiar la fecha del JSON por una futura.

### 3.2 Pedir los tokens (pegar una vez)

```bash
API=http://localhost:8000

# token <correo>: hace login en /api/token/ y devuelve solo el token
token() { curl -s -X POST "$API/api/token/" -d "username=$1&password=prueba123" | sed 's/.*"token":"\([^"]*\)".*/\1/'; }

# put <url> <token> '<json>': manda el PUT y muestra la respuesta y el código HTTP.
# El JSON va por la entrada (printf | --data-binary @-) para que las tildes lleguen en UTF-8
# también en Git Bash de Windows.
put() { printf "%s" "$3" | curl -s -w "\n-> HTTP %{http_code}\n" -X PUT "$API$1" -H "Authorization: Token $2" -H "Content-Type: application/json" --data-binary @-; }

ENC=$(token encargado@prueba.cl)
DOC=$(token docente@prueba.cl)
DEP=$(token departamento@prueba.cl)
echo "encargado=$ENC docente=$DOC departamento=$DEP"
```

Si alguno de los tres sale vacío o con `non_field_errors`, no se cargaron los fixtures o el servidor no está corriendo.

### 3.3 Usuarios — `/api/usuarios/{id}/` (Johann)

```bash
# 1.1 Correo repetido → 400 correo: "Ya existe un usuario con el correo encargado@prueba.cl."
put /api/usuarios/2/ "$ENC" '{"nombre": "Prof. Ana Morales", "correo": "encargado@prueba.cl", "rol": "docente", "activo": true}'

# 1.2 Dejar el sistema sin encargado → 400 "Debe quedar al menos un encargado activo."
put /api/usuarios/1/ "$ENC" '{"nombre": "Pedro Soto", "correo": "encargado@prueba.cl", "rol": "docente", "activo": true}'

# 1.3 Contraseña débil → 400 contrasena: corta, común y solo numérica
put /api/usuarios/2/ "$ENC" '{"nombre": "Prof. Ana Morales", "correo": "docente@prueba.cl", "rol": "docente", "activo": true, "contrasena": "123"}'

# 1.4 Rol que no existe → 400 rol: "admin" no es una elección válida
put /api/usuarios/2/ "$ENC" '{"nombre": "Prof. Ana Morales", "correo": "docente@prueba.cl", "rol": "admin", "activo": true}'

# 1.5 Docente intenta editar usuarios → 403
put /api/usuarios/2/ "$DOC" '{"nombre": "Ana", "correo": "docente@prueba.cl", "rol": "encargado", "activo": true}'
```

### 3.4 Configuración: categorías, torres y salas (Johann)

```bash
# 2.1 Categoría con nombre repetido → 400 nombre
put /api/categorias/2/ "$ENC" '{"nombre": "Instrumento", "descripcion": "Materiales que se gastan con el uso, como guantes.", "usa_stock_minimo": true, "usa_numero_serie": false}'

# 2.2 Descripción de más de 120 caracteres → 400 descripcion
put /api/categorias/2/ "$ENC" '{"nombre": "Insumo", "descripcion": "Materiales que se gastan con el uso, como guantes, mascarillas, papel filtro, toallas, pipetas desechables y muchos otros elementos de laboratorio.", "usa_stock_minimo": true, "usa_numero_serie": false}'

# 2.3 Docente intenta editar una categoría → 403
put /api/categorias/1/ "$DOC" '{"nombre": "Instrumento", "descripcion": "Prueba"}'

# 2.4 Torre repetida → 400 letra: "La torre B ya existe."
put /api/torres/2/ "$ENC" '{"letra": "B"}'

# 2.5 Torre que no es una letra → 400 letra
put /api/torres/2/ "$ENC" '{"letra": "7"}'

# 2.6 Sala repetida en la misma torre → 400 "La sala B307 ya existe."
put /api/salas/1/ "$ENC" '{"torre": 1, "numero": "307"}'

# 2.7 Número de sala con letras → 400 numero
put /api/salas/1/ "$ENC" '{"torre": 1, "numero": "30A"}'

# 2.8 Sala en una torre que no existe → 400 torre
put /api/salas/1/ "$ENC" '{"torre": 99, "numero": "302"}'
```

### 3.5 Inventario: recursos, unidades y movimientos (Johann)

```bash
# 3.1 Fecha de adquisición futura → 400 fecha_adquisicion
put /api/recursos/7/ "$ENC" '{"nombre": "Guantes de nitrilo (caja 100 un.)", "categoria": 2, "sala": 5, "bodega": "Bodega 2", "mueble": "Mueble 1", "stock_minimo": 5, "fecha_adquisicion": "2030-01-01"}'

# 3.2 Cambiar la cantidad sin un movimiento → 400 cantidad_disponible
put /api/recursos/7/ "$ENC" '{"nombre": "Guantes de nitrilo (caja 100 un.)", "categoria": 2, "sala": 5, "bodega": "Bodega 2", "mueble": "Mueble 1", "stock_minimo": 5, "cantidad_disponible": 50}'

# 3.3 PUT sin un campo obligatorio → 400 bodega: "Este campo es requerido."
put /api/recursos/7/ "$ENC" '{"nombre": "Guantes de nitrilo (caja 100 un.)", "categoria": 2, "sala": 5, "mueble": "Mueble 1"}'

# 3.4 Categoría que no existe → 400 categoria
put /api/recursos/7/ "$ENC" '{"nombre": "Guantes de nitrilo (caja 100 un.)", "categoria": 99, "sala": 5, "bodega": "Bodega 2", "mueble": "Mueble 1"}'

# 3.5 Departamento intenta editar un recurso → 403
put /api/recursos/7/ "$DEP" '{"nombre": "Guantes de nitrilo (caja 100 un.)", "categoria": 2, "sala": 5, "bodega": "Bodega 2", "mueble": "Mueble 1", "stock_minimo": 5, "fecha_adquisicion": "2030-01-01"}'

# 3.6 Cambiar el estado de una unidad sin un movimiento → 400 estado
put /api/unidades/13/ "$ENC" '{"recurso": 1, "numero": "FLK-0013", "estado": "disponible"}'

# 3.7 Número de serie repetido en el recurso → 400 numero
put /api/unidades/13/ "$ENC" '{"recurso": 1, "numero": "FLK-0001", "estado": "danado"}'

# 3.8 Estado que no existe → 400 estado: "roto" no es una elección válida
put /api/unidades/13/ "$ENC" '{"recurso": 1, "numero": "FLK-0013", "estado": "roto"}'

# 3.9 Editar el historial → 405 Método "PUT" no permitido
put /api/movimientos/1/ "$ENC" '{"motivo": "cambiado"}'
```

### 3.6 Reservas — `/api/reservas/{id}/` (Martín)

```bash
# 4.1 Fecha pasada → 400 fecha: "No se puede reservar en una fecha pasada."
put /api/reservas/1/ "$DOC" '{"recurso": 1, "sala": 1, "cantidad": 5, "fecha": "2026-01-10", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Química I", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'

# 4.2 Hora de fin antes de la de inicio → 400 hora_fin
put /api/reservas/1/ "$DOC" '{"recurso": 1, "sala": 1, "cantidad": 5, "fecha": "2026-12-10", "hora_inicio": "08:30", "hora_fin": "08:00", "asignatura": "Química I", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'

# 4.3 Más unidades de las que hay → 400 cantidad: "... Disponibles en ese horario: 12."
put /api/reservas/1/ "$DOC" '{"recurso": 1, "sala": 1, "cantidad": 50, "fecha": "2026-12-10", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Química I", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'

# 4.4 Cantidad 0 → 400 cantidad: "Debes reservar al menos 1 unidad."
put /api/reservas/1/ "$DOC" '{"recurso": 1, "sala": 1, "cantidad": 0, "fecha": "2026-12-10", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Química I", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'

# 4.5 Termómetros ocupados por otro docente → 400 cantidad: "... Disponibles en ese horario: 5."
put /api/reservas/5/ "$DOC" '{"recurso": 6, "sala": 5, "cantidad": 6, "fecha": "2026-12-09", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Física II", "motivo": "Práctico de temperatura", "cancelada": false}'

# 4.6 Sala ocupada por otro docente → 400 sala: "La sala C205 ya está reservada ..."
put /api/reservas/5/ "$DOC" '{"recurso": 6, "sala": 4, "cantidad": 5, "fecha": "2026-12-09", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Física II", "motivo": "Práctico de temperatura", "cancelada": false}'

# 4.7 Docente edita la reserva de otro → 404 (para ella esa reserva "no existe")
put /api/reservas/4/ "$DOC" '{"recurso": 2, "sala": 2, "cantidad": 2, "fecha": "2026-12-08", "hora_inicio": "14:00", "hora_fin": "15:30", "asignatura": "Electrónica Básica", "motivo": "Medición de señales", "cancelada": false}'

# 4.8 Encargado cambia datos de una reserva → 400 asignatura: "El encargado solo puede cancelar reservas ..."
put /api/reservas/1/ "$ENC" '{"recurso": 1, "sala": 1, "cantidad": 5, "fecha": "2026-12-10", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Otra asignatura", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'

# 4.9 Departamento intenta editar → 403
put /api/reservas/1/ "$DEP" '{"recurso": 1, "sala": 1, "cantidad": 5, "fecha": "2026-12-10", "hora_inicio": "08:30", "hora_fin": "10:00", "asignatura": "Otra asignatura", "motivo": "Práctica de laboratorio: medición de temperatura", "cancelada": false}'
```

### 3.7 Incidencias — `/api/incidencias/{id}/` (Diego)

```bash
# 5.1 Volver de "Resuelta" a "Pendiente" → 400 estado
put /api/incidencias/3/ "$ENC" '{"recurso": 8, "descripcion": "Derrame menor de sulfato de cobre sobre mesón de trabajo al manipular el frasco.", "docente_presente": 5, "hay_afectados": true, "detalle_afectados": "Alumno presentó irritación cutánea leve en antebrazo. Se aplicó lavado con abundante agua según protocolo.", "estado": "pendiente"}'

# 5.2 Volver de "En revisión" a "Pendiente" → 400 estado
put /api/incidencias/1/ "$ENC" '{"recurso": 1, "unidad": 13, "descripcion": "Punta de prueba rota durante la medición de resistencia en el laboratorio de Electrónica.", "docente_presente": 2, "hay_afectados": false, "detalle_afectados": "", "estado": "pendiente"}'

# 5.3 Estado que no existe → 400 estado: "cerrada" no es una elección válida
put /api/incidencias/2/ "$ENC" '{"recurso": 6, "unidad": 100, "descripcion": "Pantalla LCD sin lectura ni retroiluminación tras finalizar la experiencia de Química.", "docente_presente": 4, "hay_afectados": false, "detalle_afectados": "", "estado": "cerrada"}'

# 5.4 Afectados sin detalle → 400 detalle_afectados
put /api/incidencias/2/ "$ENC" '{"recurso": 6, "unidad": 100, "descripcion": "Pantalla LCD sin lectura ni retroiluminación tras finalizar la experiencia de Química.", "docente_presente": 4, "hay_afectados": true, "detalle_afectados": "", "estado": "pendiente"}'

# 5.5 Unidad de otro recurso → 400 unidad: "La unidad "FLK-0001" no pertenece al recurso Termómetro digital."
put /api/incidencias/2/ "$ENC" '{"recurso": 6, "unidad": 1, "descripcion": "Pantalla LCD sin lectura ni retroiluminación tras finalizar la experiencia de Química.", "docente_presente": 4, "hay_afectados": false, "detalle_afectados": "", "estado": "pendiente"}'

# 5.6 PUT sin descripción → 400 descripcion: "Este campo es requerido."
put /api/incidencias/2/ "$ENC" '{"recurso": 6, "unidad": 100, "hay_afectados": false, "estado": "pendiente"}'

# 5.7 Departamento intenta avanzar el estado → 403
put /api/incidencias/2/ "$DEP" '{"recurso": 6, "unidad": 100, "descripcion": "Pantalla LCD sin lectura ni retroiluminación tras finalizar la experiencia de Química.", "docente_presente": 4, "hay_afectados": false, "detalle_afectados": "", "estado": "en_revision"}'

# 5.8 Docente intenta editar → 403
put /api/incidencias/2/ "$DOC" '{"recurso": 6, "unidad": 100, "descripcion": "Pantalla LCD sin lectura ni retroiluminación tras finalizar la experiencia de Química.", "docente_presente": 4, "hay_afectados": false, "detalle_afectados": "", "estado": "en_revision"}'
```

### 3.8 Sin sesión

```bash
# 6.1 PUT sin token → 403 "Las credenciales de autenticación no se proveyeron."
curl -s -w "\n-> HTTP %{http_code}\n" -X PUT "$API/api/recursos/7/" -H "Content-Type: application/json" -d '{"nombre": "X"}'
```

Al terminar, la base queda igual que después del `loaddata`: ningún PUT debería haber guardado nada.

---

## 4. Pruebas de carga (Locust)

Simulan muchos usuarios usando la API al mismo tiempo y miden cuántas peticiones por segundo aguanta, cuánto demora cada una y cuántas fallan. Los escenarios están en `carga/locustfile.py`.

| Escenario | Clase Locust | Rol | Qué hace |
|---|---|---|---|
| C1 | `UsuarioVerInventario` | Docente | Lista, busca y pagina recursos |
| C2 | `UsuarioDisponibilidad` | Docente | Consulta `/api/disponibilidad/` |
| C3 | `UsuarioReservas` | Docente | Crea una reserva y la cancela |
| C4 | `UsuarioAlertas` | Encargado | Panel de alertas (el más pesado) |
| C5 | `UsuarioMixto` | Docente | Todo lo anterior mezclado |

### 4.1 Preparar

Necesita la base con los fixtures (igual que en 3.1) y el servidor corriendo:

```bash
# Terminal 1
python manage.py runserver
```

### 4.2 Prueba rápida (10 segundos, 5 usuarios)

Sirve para comprobar que todo funciona antes de las corridas largas. Debe terminar con `0(0.00%)` en la columna `# fails`.

```bash
# Terminal 2 (con el venv activado)
locust -f carga/locustfile.py --headless -u 5 -r 5 -t 10s --host=http://localhost:8000 --only-summary UsuarioMixto
```

### 4.3 Corridas completas en local (1 minuto cada una)

`-u` es la cantidad de usuarios, `-r 5` suma 5 usuarios por segundo y `--csv` guarda los resultados en `carga/resultados/` (no se suben a git). En PowerShell se escribe en una sola línea igual que aquí.

```bash
# C1 — Ver inventario
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c1_local_10 UsuarioVerInventario
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c1_local_25 UsuarioVerInventario
locust -f carga/locustfile.py --headless -u 50 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c1_local_50 UsuarioVerInventario

# C2 — Consultar disponibilidad
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c2_local_10 UsuarioDisponibilidad
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c2_local_25 UsuarioDisponibilidad
locust -f carga/locustfile.py --headless -u 50 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c2_local_50 UsuarioDisponibilidad

# C3 — Crear y cancelar reserva
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c3_local_10 UsuarioReservas
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c3_local_25 UsuarioReservas
locust -f carga/locustfile.py --headless -u 50 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c3_local_50 UsuarioReservas

# C4 — Panel de alertas
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c4_local_10 UsuarioAlertas
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c4_local_25 UsuarioAlertas
locust -f carga/locustfile.py --headless -u 50 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c4_local_50 UsuarioAlertas

# C5 — Uso mixto
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c5_local_10 UsuarioMixto
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c5_local_25 UsuarioMixto
locust -f carga/locustfile.py --headless -u 50 -r 5 -t 1m --host=http://localhost:8000 --csv carga/resultados/c5_local_50 UsuarioMixto
```

### 4.4 Contra Render (máximo 25 usuarios)

El plan gratuito de Render tiene poca CPU: con más de 25 usuarios se satura. Las claves reales de Render se pasan por variables de entorno, nunca en el código.

```bash
# Git Bash / macOS
export SGIL_DOCENTE_PASS="<clave_docente>"
export SGIL_ENCARGADO_PASS="<clave_encargado>"

# PowerShell
$env:SGIL_DOCENTE_PASS = "<clave_docente>"
$env:SGIL_ENCARGADO_PASS = "<clave_encargado>"
```

```bash
locust -f carga/locustfile.py --headless -u 10 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/c1_render_10 UsuarioVerInventario
locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --host=https://inventariobackend-0hjz.onrender.com --csv carga/resultados/c1_render_25 UsuarioVerInventario
# Para los demás escenarios se cambia la clase y el nombre del CSV:
# UsuarioDisponibilidad (c2), UsuarioReservas (c3), UsuarioAlertas (c4), UsuarioMixto (c5)
```

### 4.5 Con la interfaz web de Locust

Sin `--headless`, Locust abre una página en `http://localhost:8089` con gráficos en vivo. Ahí se elige la cantidad de usuarios y se presiona **Start**.

```bash
locust -f carga/locustfile.py --host=http://localhost:8000 UsuarioMixto
```

---

## 5. Orden recomendado para una revisión completa

1. `python manage.py check` (parte 1).
2. `python manage.py test --noinput` → 75 tests OK (parte 2.1).
3. Recargar la base y levantar `runserver` (parte 3.1).
4. Pegar la parte 3.2 y luego los bloques 3.3 a 3.8 → revisar que cada `-> HTTP` coincida con el comentario.
5. Prueba rápida de Locust (parte 4.2) y, si se necesitan números para el informe, las corridas de la parte 4.3.
