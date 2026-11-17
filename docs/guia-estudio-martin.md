# Guía de estudio — Backend SGIL (Parte de Martín: Reservas)

Guía para preparar la **demo** y la **defensa oral** de la EVA2 para **Martín Zepeda Puelles**. Está pensada para leerla con el código abierto al lado.

> **Regla de oro de la defensa:** Explica siempre con un ejemplo real de nuestro sistema.  
> *En vez de:* "Un serializer valida datos."  
> *Di:* "En `ReservaSerializer`, el método `validate()` comprueba que la fecha no sea pasada, que la hora de fin sea mayor que la de inicio, y llama a `unidades_disponibles()` en `disponibilidad.py` para rechazar la reserva si no hay stock."

---

## Índice

1. [Tu parte en 1 minuto (Qué decir al presentarte)](#1-tu-parte-en-1-minuto)
2. [Cómo viaja una petición de reserva (El diagrama mental)](#2-cómo-viaja-una-petición-de-reserva)
3. [Tus conceptos clave explicados con código](#3-tus-conceptos-clave-explicados-con-código)
4. [Recorrido por tus archivos](#4-recorrido-por-tus-archivos)
5. [Guion de la demo paso a paso (Exactamente lo que haces en pantalla)](#5-guion-de-la-demo-paso-a-paso)
6. [Preguntas y respuestas probables del docente](#6-preguntas-y-respuestas-probables-del-docente)
7. [Recetas para cambios en vivo (Si el profe te pide codear)](#7-recetas-para-cambios-en-vivo)
8. [Códigos HTTP que vas a ver y explicar](#8-códigos-http-que-vas-a-ver-y-explicar)

---

## 1. Tu parte en 1 minuto

**Qué decir cuando te toque hablar:**

> "Mi área en el proyecto es el módulo de **Reservas** (`reservas/`). Implementé todo el ciclo con el que los docentes solicitan recursos y salas para sus clases (historias **HU-03**, **HU-07** y **HU-08**).
> Mi código se encarga de resolver tres problemas críticos:
> 1. **Control de stock por horario:** que ningún docente pueda reservar más unidades de las que hay libres en ese bloque específico.
> 2. **Conflicto de salas:** evitar que dos docentes choquen en la misma sala al mismo tiempo.
> 3. **Seguridad y auditoría:** cada docente solo ve y gestiona sus propias reservas ('Mis reservas', **RNF-08**), y ninguna reserva se elimina físicamente de la base de datos; solo se cancelan para conservar el historial (**RNF-06**).
> Además, creé el endpoint calculado `/api/disponibilidad/` mediante una `APIView` para consultar unidades y salas libres en tiempo real."

**Tus números para recordar:**
* **1 modelo propio:** `Reserva` (con 3 claves foráneas con `PROTECT`: docente, recurso y sala).
* **2 endpoints:** `POST/GET/PATCH /api/reservas/` (CRUD en ViewSet) y `GET /api/disponibilidad/` (calculado en APIView).
* **4 estados calculados:** Programada, En curso, Realizada y Cancelada.
* **1 archivo auxiliar de lógica pura:** `reservas/disponibilidad.py` (con `se_cruzan`, `unidades_disponibles` y `sala_esta_ocupada`).

---

## 2. Cómo viaja una petición de reserva

Ejemplo: la docente Ana Morales hace `POST /api/reservas/` solicitando 2 microscopios:

```
 Navegador (API navegable DRF)
     │  POST /api/reservas/  {"recurso": 1, "sala": 1, "cantidad": 2, "fecha": "2026-11-20", ...}
     ▼
 1. sgil/urls.py ─────────── detecta path('api/', include('reservas.urls'))
     ▼
 2. reservas/urls.py ─────── el DefaultRouter sabe que 'reservas' va a ReservaViewSet
     ▼
 3. AUTENTICACIÓN ────────── SessionAuthentication verifica la cookie del "Log in" (es docente@prueba.cl)
     ▼
 4. PERMISOS ─────────────── IsAuthenticated confirma que hay sesión activa
     ▼
 5. SERIALIZER ───────────── ReservaSerializer(data=request.data)
     │                       - Valida tipos de datos y campos requeridos
     │                       - validate():
     │                           * ¿Fecha no pasada? OK
     │                           * ¿hora_fin > hora_inicio? OK
     │                           * Llama a disponibilidad.py:
     │                             - unidades_disponibles() >= 2 -> OK
     │                             - sala_esta_ocupada() == False -> OK
     ▼
 6. VISTA (perform_create) ── Inyecta automáticamente: serializer.save(docente=request.user)
     ▼
 7. BASE DE DATOS (MySQL) ── PyMySQL ejecuta el INSERT en la tabla reservas_reserva
     ▼
 8. RESPUESTA ────────────── Devuelve HTTP 201 Created con el JSON completo (incluye estado "Programada")
```

---

## 3. Tus conceptos clave explicados con código

### 3.1 Claves Foráneas con `on_delete=models.PROTECT` (`reservas/models.py`)
```python
docente = models.ForeignKey(User, on_delete=models.PROTECT, related_name='reservas')
recurso = models.ForeignKey('inventario.Recurso', on_delete=models.PROTECT, related_name='reservas')
sala = models.ForeignKey('inventario.Sala', on_delete=models.PROTECT, related_name='reservas', null=True, blank=True)
```
* **¿Por qué `PROTECT`?** Si alguien intenta borrar un Recurso o un Usuario desde el admin o la API, MySQL y Django lanzan un error `ProtectedError` impidiéndolo. No podemos permitir que se borre un equipo que tiene reservas históricas o futuras.
* **¿Por qué string `'inventario.Recurso'`?** Para evitar importación circular entre la app `inventario` y la app `reservas`.

### 3.2 Asignación automática del docente en la vista (`reservas/views.py`)
```python
def perform_create(self, serializer):
    serializer.save(docente=self.request.user)
```
* **¿Por qué no va en el formulario?** Por seguridad. Si el ID del docente viniera en el JSON, un usuario malintencionado podría enviar el ID de otro profesor y reservar a su nombre. `request.user` toma la identidad de la sesión autenticada.

### 3.3 Privacidad "Mis Reservas" con `get_queryset()` (`reservas/views.py`)
```python
def get_queryset(self):
    rol = obtener_rol(self.request.user)
    if rol == Perfil.DOCENTE:
        return Reserva.objects.filter(docente=self.request.user)
    return Reserva.objects.all()
```
* **¿Qué hace?** Si el usuario es Docente, la consulta SQL filtra automáticamente `WHERE docente_id = X`. Si es Encargado o Departamento, devuelve todas las reservas del instituto.

### 3.4 Auditoría y borrado lógico (`cancelada = True`)
```python
http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']
```
* **¿Por qué no hay DELETE?** Cumple el requisito **RNF-06**: las reservas no se borran para mantener métricas institucionales de uso de laboratorio. Se cancelan enviando un `PATCH` con `{"cancelada": true}`.

### 3.5 Algoritmo de traslape (`reservas/disponibilidad.py`)
```python
def se_cruzan(inicio1, fin1, inicio2, fin2):
    return inicio1 < fin2 and fin1 > inicio2
```
* **¿Cómo funciona?** Dos bloques horarios se solapan si uno empieza antes de que el otro termine Y termina después de que el otro empiece. Si una reserva es de 08:30 a 10:00 y la otra de 10:00 a 11:30, la función da `False` porque solo tocan el límite.

### 3.6 Campos calculados con `SerializerMethodField` (`reservas/serializers.py`)
```python
estado = serializers.SerializerMethodField()

def get_estado(self, reserva):
    if reserva.cancelada:
        return 'Cancelada'
    # Compara fecha y hora actual contra inicio y fin
    # Retorna: 'Programada', 'En curso' o 'Realizada'
```
* **¿Por qué no es un campo de la tabla?** Porque el estado cambia con el paso del tiempo. Si lo guardáramos en MySQL, tendríamos que correr un cron job cada minuto para cambiar de "Programada" a "En curso". Al calcularlo al vuelo, siempre está actualizado.

---

## 4. Recorrido por tus archivos

Tu trabajo está concentrado en la carpeta `reservas/`:

* **`models.py`:** Define la tabla `Reserva` (docente, recurso, sala, cantidad, fecha, horas, asignatura, motivo, cancelada, creada_en).
* **`serializers.py`:** Convierte entre JSON y Modelo. Incluye campos legibles (`source='recurso.nombre'`, `source='sala.codigo'`), el estado dinámico y todas las validaciones de negocio en `validate()`.
* **`disponibilidad.py`:** Módulo de lógica desacoplada. Contiene `se_cruzan()`, `unidades_disponibles()` y `sala_esta_ocupada()`.
* **`permisos.py`:** Define la clase `EsDuenoOEncargado` usando `has_object_permission()` para que un docente no pueda modificar reservas ajenas.
* **`views.py`:** 
  1. `ReservaViewSet` (`ModelViewSet`): CRUD con filtros (`fecha`, `recurso`, `sala`, `cancelada`), búsqueda y orden.
  2. `DisponibilidadView` (`APIView`): endpoint `GET /api/disponibilidad/` que recibe parámetros por URL y devuelve unidades y salas libres.
* **`urls.py`:** Registra el router para `/api/reservas/` y la ruta para `/api/disponibilidad/`.
* **`fixtures/reservas.json`:** Datos de prueba con reservas de docentes.

---

## 5. Guion de la demo paso a paso

Ensaya este recorrido exacto (toma 3 a 4 minutos):

### 1. Demostrar protección sin sesión (403)
* Abre [http://127.0.0.1:8000/api/reservas/](http://127.0.0.1:8000/api/reservas/) sin sesión (o en ventana de incógnito).
* Muestra el error `403 Forbidden`: *"Sin iniciar sesión, la API no permite leer ni crear reservas."*

### 2. Login como Docente y "Mis Reservas"
* Haz clic en **Log in** e ingresa con:
  * **Usuario:** `docente@prueba.cl`
  * **Clave:** `prueba123`
* Entra a [http://127.0.0.1:8000/api/reservas/](http://127.0.0.1:8000/api/reservas/).
* Explica: *"Como soy la profesora Ana Morales, solo veo mis propias reservas. Esto se logra mediante el método `get_queryset()`."*

### 3. Provocar error de sobre-reserva (Stock insuficiente)
* En el formulario inferior (formato raw JSON), intenta reservar 50 unidades del recurso 1:
  ```json
  {
      "recurso": 1,
      "sala": 1,
      "cantidad": 50,
      "fecha": "2026-11-20",
      "hora_inicio": "08:30:00",
      "hora_fin": "10:00:00",
      "asignatura": "Química"
  }
  ```
* Presiona **POST** y muestra el error `400 Bad Request`:
  *"El sistema rechaza la solicitud porque `unidades_disponibles()` calcula en vivo que no hay 50 unidades libres en ese tramo horario."*

### 4. Crear una reserva exitosa
* Cambia la cantidad a `2` y presiona **POST**.
* Muestra la respuesta `201 Created`:
  *"Vemos que el docente se asignó solo ('Prof. Ana Morales') mediante `perform_create`, la sala muestra su código 'B307' gracias a `source='sala.codigo'`, y su estado inicial es 'Programada'."*

### 5. Cancelar la reserva (Sin DELETE)
* Entra al detalle de la reserva recién creada (ej. `/api/reservas/5/`).
* Muestra que **no existe el botón DELETE**.
* En la pestaña **Raw data**, selecciona **PATCH** y envía:
  ```json
  {"cancelada": true}
  ```
* Muestra que el campo `cancelada` ahora es `true` y el estado cambió a `"Cancelada"`.

### 6. Consultar la Disponibilidad en vivo (APIView)
* Abre en otra pestaña:
  [http://127.0.0.1:8000/api/disponibilidad/?recurso=1&fecha=2026-11-20&hora_inicio=08:30&hora_fin=10:00](http://127.0.0.1:8000/api/disponibilidad/?recurso=1&fecha=2026-11-20&hora_inicio=08:30&hora_fin=10:00)
* Explica: *"Este endpoint lo construí con una `APIView`. Devuelve cuántas unidades libres quedan de ese recurso y qué salas están libres en ese horario."*

### 7. Login como Encargado
* Cierra sesión y entra como `encargado@prueba.cl` (clave: `prueba123`).
* Abre [http://127.0.0.1:8000/api/reservas/](http://127.0.0.1:8000/api/reservas/).
* Explica: *"El encargado tiene visibilidad global de las reservas de todos los profesores y puede cancelarlas si ocurre una emergencia en el laboratorio."*

---

## 6. Preguntas y respuestas probables del docente

**P1: ¿Por qué usaste `ModelViewSet` en reservas pero `APIView` en disponibilidad?**  
> **R:** *"Porque las reservas son una entidad en base de datos con operaciones CRUD completas (listar, crear, ver detalle, editar). En cambio, la disponibilidad no es una tabla, sino un cálculo en memoria a partir de parámetros que vienen en la URL (`query_params`). DRF recomienda `ModelViewSet` para modelos y `APIView` para acciones o consultas calculadas."*

**P2: ¿Por qué la lógica de disponibilidad no la metiste directamente en la vista?**  
> **R:** *"Por separación de responsabilidades. La vista solo debe atender peticiones HTTP y devolver respuestas. La lógica de cálculo de horarios y stock la aislé en `disponibilidad.py` para poder reutilizarla tanto en las validaciones del serializer como en la vista de disponibilidad, sin duplicar código."*

**P3: ¿Qué pasa si dos docentes intentan reservar la misma sala a la misma hora?**  
> **R:** *"La función `sala_esta_ocupada()` detecta que ya existe una reserva activa para esa sala en un horario que se cruza con el solicitado. El serializer arroja un `ValidationError` con código 400 avisando que la sala ya está ocupada por otro docente."*

**P4: ¿Por qué en `models.py` usaste `on_delete=models.PROTECT`?**  
> **R:** *"Porque si usamos `CASCADE`, al borrar un recurso o un usuario se borrarían automáticamente todas sus reservas pasadas y futuras. Con `PROTECT`, la base de datos bloquea el borrado garantizando la trazabilidad histórica institucional."*

---

## 7. Recetas para cambios en vivo

Si el profesor te pide: *"Modifica el código en vivo para demostrar que lo entiendes"*:

### A. "Haz que una reserva dure como mínimo 30 minutos"
Abre [reservas/serializers.py](file:///c:/Users/martin.zepeda/Downloads/inventarioBackend/reservas/serializers.py), ve al método `validate(self, attrs)` y agrega:
```python
from datetime import datetime, timedelta

# Debajo de la comprobación hora_fin <= hora_inicio:
t_inicio = datetime.combine(fecha, hora_inicio)
t_fin = datetime.combine(fecha, hora_fin)
if (t_fin - t_inicio) < timedelta(minutes=30):
    raise serializers.ValidationError({'hora_fin': 'La reserva debe durar al menos 30 minutos.'})
```

### B. "Impide hacer reservas para el día sábado o domingo"
En [reservas/serializers.py](file:///c:/Users/martin.zepeda/Downloads/inventarioBackend/reservas/serializers.py), agrega este validador específico de campo:
```python
def validate_fecha(self, valor):
    if valor.weekday() >= 5:  # 5 = Sábado, 6 = Domingo
        raise serializers.ValidationError('No se pueden realizar reservas los fines de semana.')
    return valor
```

### C. "Limita a un máximo de 5 unidades por reserva"
En [reservas/serializers.py](file:///c:/Users/martin.zepeda/Downloads/inventarioBackend/reservas/serializers.py):
```python
def validate_cantidad(self, valor):
    if valor > 5:
        raise serializers.ValidationError('No puedes reservar más de 5 unidades en una sola solicitud.')
    return valor
```

---

## 8. Códigos HTTP que vas a ver y explicar

| Código | Significado | En qué momento lo muestras en tu demo |
|---|---|---|
| **`200 OK`** | Petición exitosa | Al listar tus reservas (`GET /api/reservas/`) o consultar disponibilidad. |
| **`201 Created`** | Creado con éxito | Al enviar el `POST` para crear una reserva válida. |
| **`400 Bad Request`** | Error de validación | Al intentar pedir más stock del disponible o una fecha pasada. |
| **`403 Forbidden`** | Prohibido / Sin permiso | Al ingresar sin iniciar sesión o si un docente intenta alterar la reserva de otro. |
| **`405 Method Not Allowed`** | Método no permitido | Si alguien intenta enviar una petición `DELETE` (deshabilitada por diseño). |

