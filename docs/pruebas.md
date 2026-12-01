# Pruebas automáticas del back (Django TestCase)

Tabla de todos los tests del back (EVA3, tarea D6 de `docs/plan-eva3.md`): archivo, qué prueba, qué requisito cubre y el comando para correr **cada test solo**.
Los tests usan `APITestCase` de Django REST Framework, que hereda de `TestCase` de Django.

**Índice de pruebas del proyecto:**
- Back (este archivo): [`inventarioBackend/docs/pruebas.md`](https://github.com/johanncortes/inventarioBackend/blob/main/docs/pruebas.md)
- Front (Jest + React Testing Library): [`Proyecto_C.Basicas_Ucen/docs/pruebas.md`](https://github.com/diegod117/Proyecto_C.Basicas_Ucen/blob/main/docs/pruebas.md)
- Pruebas en el navegador (front): [`Proyecto_C.Basicas_Ucen/docs/pruebas-navegador.md`](https://github.com/diegod117/Proyecto_C.Basicas_Ucen/blob/main/docs/pruebas-navegador.md)
- Pruebas de carga con Locust (back): `docs/pruebas-carga.md` (resultados locales listos; faltan los de Render, M6)

## Tests para la demo

Cuatro tests rápidos (cada uno corre en segundos) y fáciles de explicar, de áreas distintas. Se corren desde `inventarioBackend` con el venv activado (sección 1).

1. **Permisos por rol:** el docente recibe 403 al intentar cambiar el estado de una incidencia, y el estado sigue igual en la base (RNF-03).
   `python manage.py test incidencias.tests.EstadoIncidenciaTests.test_docente_no_puede_cambiar_el_estado_403`
2. **Regla de negocio:** aunque el POST diga "resuelta", la incidencia nace "pendiente", porque el estado lo pone el sistema (HU-10, CA-04.3).
   `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_nace_pendiente_aunque_manden_otro_estado`
3. **Alertas calculadas:** si se reponen los guantes, la alerta de reposición desaparece sola, porque Django calcula las alertas en cada petición (CA-05.3).
   `python manage.py test incidencias.tests.AlertasTests.test_alerta_de_reposicion_desaparece_al_reponer`
4. **Otra área (importación del Excel, Johann):** si una fila de la tanda está mala, responde 400 y no se guarda ninguna, ni siquiera las buenas (`transaction.atomic`, HU-16).
   `python manage.py test inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada`

---

## 1. Antes de correr los tests

1. Activar el entorno virtual, desde la carpeta `inventarioBackend`:
   - Windows: `venv\Scripts\activate`
   - macOS: `source venv/bin/activate`
2. PostgreSQL tiene que estar corriendo en `127.0.0.1:5432` (README, sección 2.1).
3. El usuario `sgil` necesita el permiso **CREATEDB**, porque Django crea su propia base de prueba. `bd/crear_bd.sql` ya lo crea así. Para revisarlo: `psql -U postgres -c "\du sgil"` (en "Atributos" debe decir "Crear BD").
4. Cada corrida crea una base vacía `test_sgil_db` y la borra al terminar. **No toca `sgil_db`**, y no hace falta `runserver` ni `loaddata`: cada test crea sus propios datos.
5. Si una corrida se cortó a la mitad, la próxima vez Django pregunta si borra la `test_sgil_db` que quedó. Para que la borre sin preguntar, se agrega `--noinput` al final de cualquier comando.

## 2. Comandos generales

| Qué se corre | Comando |
|---|---|
| Todos los tests del back | `python manage.py test` |
| Todos los de una app | `python manage.py test incidencias` |
| Una clase | `python manage.py test incidencias.tests.AlertasTests` |
| Un solo test | `python manage.py test incidencias.tests.AlertasTests.test_tipo_inexistente_400` |

El formato es `app.tests.Clase.metodo`. Al terminar, Django muestra `Ran N tests` y `OK` si todos pasaron.
El total del proyecto no se escribe aquí: lo entrega `python manage.py test`.

## 3. Tests por app

Cada integrante edita **solo su sección** (entre sus marcadores), igual que en el README.

<!-- ===== Usuarios e inventario (Johann) ===== -->

### 3.1 usuarios (Johann) — `usuarios/tests.py` — 11 tests

Toda la app: `python manage.py test usuarios`

#### TokenTests — POST /api/token/ (login del front)

Clase completa: `python manage.py test usuarios.tests.TokenTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_login_correcto_entrega_el_token` | Con la clave correcta responde 200 y entrega el token guardado para ese usuario | RNF-03 | `python manage.py test usuarios.tests.TokenTests.test_login_correcto_entrega_el_token` |
| `test_clave_mala_no_entrega_token` | Con una clave incorrecta responde 400 y no entrega token | RNF-03 | `python manage.py test usuarios.tests.TokenTests.test_clave_mala_no_entrega_token` |
| `test_usuario_desactivado_no_entrega_token` | Un usuario desactivado no puede iniciar sesión (400) | HU-15, CA-15.3 | `python manage.py test usuarios.tests.TokenTests.test_usuario_desactivado_no_entrega_token` |

#### YoTests — GET /api/usuarios/yo/ (el front arma el menú con el rol)

Clase completa: `python manage.py test usuarios.tests.YoTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_yo_devuelve_el_rol_del_docente` | Con el token del docente devuelve su rol, correo y nombre, sin la contraseña | RNF-03 | `python manage.py test usuarios.tests.YoTests.test_yo_devuelve_el_rol_del_docente` |
| `test_yo_devuelve_el_rol_del_encargado` | Con el token del encargado devuelve el rol "encargado" | RNF-03 | `python manage.py test usuarios.tests.YoTests.test_yo_devuelve_el_rol_del_encargado` |
| `test_yo_sin_token_403` | Sin token responde 403 | RNF-03 | `python manage.py test usuarios.tests.YoTests.test_yo_sin_token_403` |

#### PermisosUsuariosTests — /api/usuarios/ (solo el encargado)

Clase completa: `python manage.py test usuarios.tests.PermisosUsuariosTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_encargado_lista_usuarios` | El encargado lista los usuarios (200) | HU-15, RF-14 | `python manage.py test usuarios.tests.PermisosUsuariosTests.test_encargado_lista_usuarios` |
| `test_encargado_crea_usuario_201` | Se crean el usuario y su perfil con el rol, y la contraseña queda encriptada | HU-15, RF-14 | `python manage.py test usuarios.tests.PermisosUsuariosTests.test_encargado_crea_usuario_201` |
| `test_docente_no_lista_ni_crea_usuarios_403` | El docente recibe 403 al listar y al crear, y no se crea nada | CA-15.1, RNF-03 | `python manage.py test usuarios.tests.PermisosUsuariosTests.test_docente_no_lista_ni_crea_usuarios_403` |
| `test_departamento_no_lista_ni_crea_usuarios_403` | El departamento recibe 403 al listar y al crear | CA-15.1, RNF-03 | `python manage.py test usuarios.tests.PermisosUsuariosTests.test_departamento_no_lista_ni_crea_usuarios_403` |
| `test_sin_sesion_403` | Sin sesión responde 403 | RNF-03 | `python manage.py test usuarios.tests.PermisosUsuariosTests.test_sin_sesion_403` |

### 3.2 inventario (Johann) — `inventario/tests.py` — 24 tests

Toda la app: `python manage.py test inventario`

#### ImportarRecursosTests — POST /api/recursos/importar/ (carga del Excel por tandas)

Clase completa: `python manage.py test inventario.tests.ImportarRecursosTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_encargado_importa_la_tanda_201` | El encargado crea los 2 recursos y las 2 unidades de la balanza (201) | HU-16, RF-15 | `python manage.py test inventario.tests.ImportarRecursosTests.test_encargado_importa_la_tanda_201` |
| `test_docente_no_puede_importar_403` | Solo el encargado importa: el docente recibe 403 y no se crea nada | HU-16, RNF-03 | `python manage.py test inventario.tests.ImportarRecursosTests.test_docente_no_puede_importar_403` |
| `test_sin_sesion_403` | Sin sesión ni token responde 403 | RNF-03 | `python manage.py test inventario.tests.ImportarRecursosTests.test_sin_sesion_403` |
| `test_una_fila_mala_da_400_y_no_guarda_nada` | Si una fila tiene errores responde 400 con los errores de esa fila y no se guarda ninguna | HU-16, RF-15 | `python manage.py test inventario.tests.ImportarRecursosTests.test_una_fila_mala_da_400_y_no_guarda_nada` |
| `test_acepta_nombres_largos_de_la_planilla` | Un nombre de 338 caracteres, como en la planilla real, se guarda | HU-16, RF-15 | `python manage.py test inventario.tests.ImportarRecursosTests.test_acepta_nombres_largos_de_la_planilla` |
| `test_sin_lista_de_recursos_da_400` | Un cuerpo sin "recursos", o con la lista vacía, responde 400 | HU-16 | `python manage.py test inventario.tests.ImportarRecursosTests.test_sin_lista_de_recursos_da_400` |

#### CrearRecursoTests — POST /api/recursos/ (todos leen, solo el encargado crea)

Clase completa: `python manage.py test inventario.tests.CrearRecursoTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_encargado_crea_recurso_201` | Se crea el recurso y `save()` arma solo el código de ubicación (`B307-B1-M2`) | HU-11, CA-11.1 | `python manage.py test inventario.tests.CrearRecursoTests.test_encargado_crea_recurso_201` |
| `test_docente_no_crea_recurso_403` | El docente puede ver el inventario, pero no crear: 403 y no se guarda nada | RNF-03 (el test dice RNF-05) | `python manage.py test inventario.tests.CrearRecursoTests.test_docente_no_crea_recurso_403` |

#### BusquedaSinTildesTests — GET /api/recursos/?search= (sin importar tildes ni mayúsculas)

Clase completa: `python manage.py test inventario.tests.BusquedaSinTildesTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_sin_tilde_encuentra_el_nombre_con_tilde` | "multimetro" encuentra "Multímetro Fluke 87V" y "analitica" encuentra "Balanza analítica" | RF-02, HU-01 (el test dice CA-01.2) | `python manage.py test inventario.tests.BusquedaSinTildesTests.test_sin_tilde_encuentra_el_nombre_con_tilde` |
| `test_con_tilde_y_mayusculas_tambien_encuentra` | "MULTÍMETRO" también lo encuentra | RF-02, HU-01 | `python manage.py test inventario.tests.BusquedaSinTildesTests.test_con_tilde_y_mayusculas_tambien_encuentra` |
| `test_busca_por_numero_de_serie_de_una_unidad` | "flk-0001" encuentra el recurso por el número de serie de su unidad | RF-02, RF-11 | `python manage.py test inventario.tests.BusquedaSinTildesTests.test_busca_por_numero_de_serie_de_una_unidad` |
| `test_texto_que_no_existe_no_encuentra_nada` | "microscopio" devuelve una lista vacía | RF-02, HU-01 | `python manage.py test inventario.tests.BusquedaSinTildesTests.test_texto_que_no_existe_no_encuentra_nada` |

#### MovimientoTests — POST /api/movimientos/ (los movimientos cambian las cantidades)

Clase completa: `python manage.py test inventario.tests.MovimientoTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_cambio_de_estado_pasa_cantidad_de_disponible_a_danado` | 3 guantes pasan de Disponible a Dañado: quedan 7 y 3, y el movimiento queda a nombre del encargado | HU-02, RF-01, HU-06 | `python manage.py test inventario.tests.MovimientoTests.test_cambio_de_estado_pasa_cantidad_de_disponible_a_danado` |
| `test_entrada_suma_a_disponible` | Una entrada por reposición de 5 deja 15 disponibles | HU-14, CA-14.1 | `python manage.py test inventario.tests.MovimientoTests.test_entrada_suma_a_disponible` |
| `test_cambio_de_estado_de_una_unidad_con_numero_de_serie` | La unidad FLK-0001 pasa a Dañado: el multímetro queda con 0 disponibles y 1 dañado | HU-02, HU-12 | `python manage.py test inventario.tests.MovimientoTests.test_cambio_de_estado_de_una_unidad_con_numero_de_serie` |
| `test_no_se_mueven_mas_unidades_de_las_que_hay_400` | Pasar 20 guantes cuando hay 10 responde 400 y las cantidades no cambian | HU-02, RF-01 | `python manage.py test inventario.tests.MovimientoTests.test_no_se_mueven_mas_unidades_de_las_que_hay_400` |

#### AjusteInventarioTests — POST /api/movimientos/ con tipo "ajuste" (botón "Editar", EVA3)

Clase completa: `python manage.py test inventario.tests.AjusteInventarioTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_ajuste_fija_las_cantidades_y_queda_en_el_historial` | Había 10 guantes disponibles; el ajuste deja 8 disponibles y 1 dañado, y el historial guarda las cantidades de antes y después, el total y el usuario | HU-06, RF-01 | `python manage.py test inventario.tests.AjusteInventarioTests.test_ajuste_fija_las_cantidades_y_queda_en_el_historial` |
| `test_sin_motivo_da_400_y_no_cambia_nada` | Un ajuste sin motivo responde 400 y no cambia las cantidades ni crea el registro | HU-06 | `python manage.py test inventario.tests.AjusteInventarioTests.test_sin_motivo_da_400_y_no_cambia_nada` |
| `test_si_falta_una_cantidad_da_400` | Si falta una de las 5 cantidades responde 400 | RF-01 | `python manage.py test inventario.tests.AjusteInventarioTests.test_si_falta_una_cantidad_da_400` |
| `test_cantidades_iguales_a_las_actuales_da_400` | Si las cantidades son iguales a las actuales responde 400 (no hay nada que ajustar) | HU-06 | `python manage.py test inventario.tests.AjusteInventarioTests.test_cantidades_iguales_a_las_actuales_da_400` |
| `test_recurso_con_numero_de_serie_no_se_ajusta_400` | Un instrumento con n° de serie no se ajusta por cantidades: se cambia el estado de cada unidad | HU-12 | `python manage.py test inventario.tests.AjusteInventarioTests.test_recurso_con_numero_de_serie_no_se_ajusta_400` |
| `test_docente_no_puede_ajustar_403` | El docente recibe 403 al intentar un ajuste | RNF-03 | `python manage.py test inventario.tests.AjusteInventarioTests.test_docente_no_puede_ajustar_403` |

#### CambioUbicacionTests — PATCH /api/recursos/{id}/ con otra sala

Clase completa: `python manage.py test inventario.tests.CambioUbicacionTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_cambio_de_ubicacion_queda_con_su_motivo` | Cambiar la sala deja en el historial la ubicación anterior, la nueva, el motivo y el usuario | HU-11, CA-11.3, RF-10 | `python manage.py test inventario.tests.CambioUbicacionTests.test_cambio_de_ubicacion_queda_con_su_motivo` |
| `test_sin_cambiar_la_sala_no_queda_registro` | Si solo cambia el nombre, no queda un cambio de ubicación en el historial | HU-11, CA-11.3 | `python manage.py test inventario.tests.CambioUbicacionTests.test_sin_cambiar_la_sala_no_queda_registro` |

<!-- ===== Fin Usuarios e inventario (Johann) ===== -->

<!-- ===== Reservas (Martín) ===== -->

### 3.3 reservas (Martín) — `reservas/tests.py` — 18 tests

Toda la app: `python manage.py test reservas`. M1: las 5 primeras clases; M2: las 3 de `/api/disponibilidad/`.

#### TestsReservasSinSesion — sin sesión

Clase completa: `python manage.py test reservas.tests.TestsReservasSinSesion`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_listar_reservas_sin_sesion_da_403` | GET /api/reservas/ sin autenticar devuelve 403 (Forbidden). | RNF-03 | `python manage.py test reservas.tests.TestsReservasSinSesion.test_listar_reservas_sin_sesion_da_403` |
| `test_crear_reserva_sin_sesion_da_403` | POST /api/reservas/ sin autenticar devuelve 403. | RNF-03 | `python manage.py test reservas.tests.TestsReservasSinSesion.test_crear_reserva_sin_sesion_da_403` |

#### TestsDocenteCreaReserva — el docente crea su reserva

Clase completa: `python manage.py test reservas.tests.TestsDocenteCreaReserva`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_docente_crea_reserva_da_201` | POST /api/reservas/ con datos válidos devuelve 201 y la reserva queda en la base. | HU-03, RF-03 | `python manage.py test reservas.tests.TestsDocenteCreaReserva.test_docente_crea_reserva_da_201` |
| `test_docente_no_puede_reservar_sin_fecha` | POST sin fecha devuelve 400. | HU-03, RF-03 | `python manage.py test reservas.tests.TestsDocenteCreaReserva.test_docente_no_puede_reservar_sin_fecha` |

#### TestsDocenteSoloVeSusReservas — cada docente ve solo las suyas

Clase completa: `python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_docente2_no_ve_reserva_de_docente1` | El docente2 lista sus reservas y el resultado está vacío. | RNF-08, RNF-03 | `python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas.test_docente2_no_ve_reserva_de_docente1` |
| `test_encargado_ve_todas_las_reservas` | El encargado lista todas las reservas (ve la del docente1). | RNF-08, RNF-03 | `python manage.py test reservas.tests.TestsDocenteSoloVeSusReservas.test_encargado_ve_todas_las_reservas` |

#### TestsValidacionDisponibilidad — no se reserva más de lo disponible

Clase completa: `python manage.py test reservas.tests.TestsValidacionDisponibilidad`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_reservar_mas_de_lo_disponible_da_400` | Pedir más unidades de las libres devuelve 400 con mensaje claro. | HU-07, HU-08 | `python manage.py test reservas.tests.TestsValidacionDisponibilidad.test_reservar_mas_de_lo_disponible_da_400` |
| `test_reservar_lo_disponible_exacto_da_201` | Pedir exactamente las unidades libres (2) devuelve 201. | HU-07, HU-08 | `python manage.py test reservas.tests.TestsValidacionDisponibilidad.test_reservar_lo_disponible_exacto_da_201` |

#### TestsCancelarReserva — cancelar

Clase completa: `python manage.py test reservas.tests.TestsCancelarReserva`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_cancelar_reserva_propia_da_200` | PATCH /api/reservas/{id}/ con {cancelada: true} cancela la reserva. | HU-03, RNF-08 | `python manage.py test reservas.tests.TestsCancelarReserva.test_cancelar_reserva_propia_da_200` |
| `test_docente2_no_puede_cancelar_reserva_ajena` | Otro docente no puede cancelar una reserva que no es suya → 404. | HU-03, RNF-08 | `python manage.py test reservas.tests.TestsCancelarReserva.test_docente2_no_puede_cancelar_reserva_ajena` |

#### TestsDisponibilidadSinSesion — /api/disponibilidad/ sin sesión

Clase completa: `python manage.py test reservas.tests.TestsDisponibilidadSinSesion`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_disponibilidad_sin_sesion_da_403` | GET /api/disponibilidad/ sin autenticar devuelve 403. | RNF-03 | `python manage.py test reservas.tests.TestsDisponibilidadSinSesion.test_disponibilidad_sin_sesion_da_403` |

#### TestsDisponibilidadParametros — /api/disponibilidad/ revisa sus parámetros

Clase completa: `python manage.py test reservas.tests.TestsDisponibilidadParametros`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_sin_parametros_da_400` | GET sin parámetros devuelve 400 con los 4 errores. | CA-03.2, CA-03.3 | `python manage.py test reservas.tests.TestsDisponibilidadParametros.test_sin_parametros_da_400` |
| `test_recurso_inexistente_da_404` | Recurso que no existe → 404. | CA-03.2, CA-03.3 | `python manage.py test reservas.tests.TestsDisponibilidadParametros.test_recurso_inexistente_da_404` |
| `test_hora_fin_antes_de_inicio_da_400` | hora_fin <= hora_inicio → 400. | CA-03.2, CA-03.3 | `python manage.py test reservas.tests.TestsDisponibilidadParametros.test_hora_fin_antes_de_inicio_da_400` |

#### TestsDisponibilidadCalculo — /api/disponibilidad/ calcula unidades y salas libres

Clase completa: `python manage.py test reservas.tests.TestsDisponibilidadCalculo`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_sin_reservas_devuelve_total_disponible` | Sin reservas previas, unidades_disponibles = cantidad_disponible del recurso. | CA-03.2, HU-07, CA-08.3 | `python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_sin_reservas_devuelve_total_disponible` |
| `test_con_reservas_descuenta_las_ocupadas` | Con 7 unidades ya reservadas en ese horario, disponibles = 10 - 7 = 3. | CA-03.2, HU-07, CA-08.3 | `python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_con_reservas_descuenta_las_ocupadas` |
| `test_devuelve_salas_libres` | La respuesta incluye el campo salas_libres como lista. | CA-03.2, HU-07, CA-08.3 | `python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_devuelve_salas_libres` |
| `test_sala_ocupada_no_aparece_en_salas_libres` | Una sala que ya tiene reserva en ese horario no aparece en salas_libres. | CA-03.2, HU-07, CA-08.3 | `python manage.py test reservas.tests.TestsDisponibilidadCalculo.test_sala_ocupada_no_aparece_en_salas_libres` |

<!-- ===== Fin Reservas (Martín) ===== -->

<!-- ===== Incidencias y alertas (Diego) ===== -->

### 3.4 incidencias (Diego) — `incidencias/tests.py` — 22 tests

Toda la app: `python manage.py test incidencias`

#### RegistrarIncidenciaTests — POST /api/incidencias/

Clase completa: `python manage.py test incidencias.tests.RegistrarIncidenciaTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_encargado_registra_incidencia_201` | El encargado registra (201) y la respuesta trae el nombre del recurso, la unidad y el docente presente | HU-04, RF-05 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_encargado_registra_incidencia_201` |
| `test_nace_pendiente_aunque_manden_otro_estado` | Aunque el POST diga "resuelta", la incidencia nace pendiente | HU-10, CA-04.3 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_nace_pendiente_aunque_manden_otro_estado` |
| `test_guarda_sola_la_fecha_y_quien_la_registra` | `registrada_por` es el usuario conectado aunque se mande otro id, y la fecha se pone sola | HU-10 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_guarda_sola_la_fecha_y_quien_la_registra` |
| `test_registrar_no_cambia_el_estado_de_la_unidad` | El estado de la unidad se cambia aparte, desde su ficha: registrar no lo cambia | CA-04.3, CA-12.4 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_registrar_no_cambia_el_estado_de_la_unidad` |
| `test_docente_no_registra_incidencia_403` | El docente recibe 403 y no se guarda nada | RNF-03 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_docente_no_registra_incidencia_403` |
| `test_sin_sesion_403` | Sin sesión ni token responde 403 | RNF-03 | `python manage.py test incidencias.tests.RegistrarIncidenciaTests.test_sin_sesion_403` |

#### EstadoIncidenciaTests — PATCH /api/incidencias/{id}/

Clase completa: `python manage.py test incidencias.tests.EstadoIncidenciaTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_docente_no_puede_cambiar_el_estado_403` | El docente recibe 403 al cambiar el estado y al verla; el estado no cambia | RNF-03 | `python manage.py test incidencias.tests.EstadoIncidenciaTests.test_docente_no_puede_cambiar_el_estado_403` |
| `test_encargado_avanza_de_pendiente_a_en_revision_200` | El encargado avanza el estado al siguiente paso (200) | HU-10 | `python manage.py test incidencias.tests.EstadoIncidenciaTests.test_encargado_avanza_de_pendiente_a_en_revision_200` |
| `test_no_se_puede_retroceder_el_estado_400` | Una incidencia resuelta no puede volver a pendiente: 400 con el error en "estado" | HU-10 | `python manage.py test incidencias.tests.EstadoIncidenciaTests.test_no_se_puede_retroceder_el_estado_400` |

#### DepartamentoIncidenciasTests — el departamento solo lee

Clase completa: `python manage.py test incidencias.tests.DepartamentoIncidenciasTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_departamento_lista_y_ve_incidencias_200` | Ve la lista (paginada) y el detalle de una incidencia | RNF-03, HU-10 | `python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_lista_y_ve_incidencias_200` |
| `test_departamento_no_registra_incidencia_403` | POST responde 403 y sigue habiendo una sola incidencia | RNF-03 | `python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_no_registra_incidencia_403` |
| `test_departamento_no_cambia_el_estado_403` | PATCH responde 403 y la incidencia sigue pendiente | RNF-03 | `python manage.py test incidencias.tests.DepartamentoIncidenciasTests.test_departamento_no_cambia_el_estado_403` |

#### AlertasTests — GET /api/alertas/ (alertas calculadas)

Clase completa: `python manage.py test incidencias.tests.AlertasTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_insumo_bajo_el_stock_minimo_aparece` | Los guantes (3 de mínimo 5) aparecen en reposición con sus cantidades | HU-09, RF-04 | `python manage.py test incidencias.tests.AlertasTests.test_insumo_bajo_el_stock_minimo_aparece` |
| `test_insumo_sobre_el_stock_minimo_no_aparece` | El alcohol (20 de mínimo 5) no aparece ni en reposición ni en la lista completa | HU-09 | `python manage.py test incidencias.tests.AlertasTests.test_insumo_sobre_el_stock_minimo_no_aparece` |
| `test_recurso_sin_stock_minimo_no_genera_reposicion` | El mesón tiene 0 disponibles, pero sin stock mínimo no genera alerta | HU-09 | `python manage.py test incidencias.tests.AlertasTests.test_recurso_sin_stock_minimo_no_genera_reposicion` |
| `test_unidad_danada_y_en_mantencion_generan_su_alerta` | La unidad dañada da una alerta de reparación y la que está en mantención, una de mantención | HU-09, CA-05.2 | `python manage.py test incidencias.tests.AlertasTests.test_unidad_danada_y_en_mantencion_generan_su_alerta` |
| `test_sin_filtro_cuenta_todas_las_alertas` | Sin `?tipo=` salen las 3 alertas, una por recurso y tipo (el número del contador del menú) | CA-05.1, CA-09.4 | `python manage.py test incidencias.tests.AlertasTests.test_sin_filtro_cuenta_todas_las_alertas` |
| `test_alerta_de_reposicion_desaparece_al_reponer` | Si los guantes vuelven a tener 10 disponibles, la alerta desaparece sola | CA-05.3 | `python manage.py test incidencias.tests.AlertasTests.test_alerta_de_reposicion_desaparece_al_reponer` |
| `test_tipo_inexistente_400` | Un tipo mal escrito (`?tipo=reposision`) responde 400 con el error en "tipo" | CA-05.2 | `python manage.py test incidencias.tests.AlertasTests.test_tipo_inexistente_400` |

#### PermisosAlertasTests — /api/alertas/ por rol

Clase completa: `python manage.py test incidencias.tests.PermisosAlertasTests`

| Test | Qué prueba | Cubre | Comando para correrlo solo |
|---|---|---|---|
| `test_departamento_ve_las_alertas_200` | El departamento ve el panel de alertas (200, paginado) | RF-04 | `python manage.py test incidencias.tests.PermisosAlertasTests.test_departamento_ve_las_alertas_200` |
| `test_docente_no_ve_las_alertas_403` | El docente recibe 403 | CA-05.4, RNF-03 | `python manage.py test incidencias.tests.PermisosAlertasTests.test_docente_no_ve_las_alertas_403` |
| `test_sin_sesion_403` | Sin sesión ni token responde 403 | RNF-03 | `python manage.py test incidencias.tests.PermisosAlertasTests.test_sin_sesion_403` |

<!-- ===== Fin Incidencias y alertas (Diego) ===== -->

## 4. Cómo agregar un test

1. Escribe el test en el `tests.py` de tu app, con un docstring que diga qué prueba y qué HU, RF o CA cubre.
2. En el **mismo PR**, agrega su fila en la tabla de su clase (o una tabla nueva si es una clase nueva), **dentro de tus marcadores**.
3. Actualiza el número de tests de tu sección. No hay un total general escrito a mano: así dos personas nunca cambian la misma línea.
4. Corre el comando de la fila tal como quedó escrito, para comprobar que está bien.
