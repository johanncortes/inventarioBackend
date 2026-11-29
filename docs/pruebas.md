# Pruebas automáticas del back (Django TestCase)

Tabla de todos los tests del back (EVA3, tarea D6 de `docs/plan-eva3.md`): archivo, qué prueba, qué requisito cubre y el comando para correr **cada test solo**.
Los tests usan `APITestCase` de Django REST Framework, que hereda de `TestCase` de Django.

**Índice de pruebas del proyecto:**
- Back (este archivo): [`inventarioBackend/docs/pruebas.md`](https://github.com/johanncortes/inventarioBackend/blob/main/docs/pruebas.md)
- Front (Jest + React Testing Library): [`Proyecto_C.Basicas_Ucen/docs/pruebas.md`](https://github.com/diegod117/Proyecto_C.Basicas_Ucen/blob/main/docs/pruebas.md)
- Pruebas en el navegador (front): [`Proyecto_C.Basicas_Ucen/docs/pruebas-navegador.md`](https://github.com/diegod117/Proyecto_C.Basicas_Ucen/blob/main/docs/pruebas-navegador.md)
- Pruebas de carga con Locust (back): `docs/pruebas-carga.md` (pendiente, M6)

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

## 4. Cómo agregar un test

1. Escribe el test en el `tests.py` de tu app, con un docstring que diga qué prueba y qué HU, RF o CA cubre.
2. En el **mismo PR**, agrega su fila en la tabla de su clase (o una tabla nueva si es una clase nueva), **dentro de tus marcadores**.
3. Actualiza el número de tests de tu sección. No hay un total general escrito a mano: así dos personas nunca cambian la misma línea.
4. Corre el comando de la fila tal como quedó escrito, para comprobar que está bien.
