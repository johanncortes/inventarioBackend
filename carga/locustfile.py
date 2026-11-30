"""
Pruebas de carga del SGIL con Locust (EVA3 — M5).

¿Cómo instalar y correr?
    pip install -r carga/requirements.txt

    # Interfaz web (modo interactivo):
    locust -f carga/locustfile.py

    # Modo headless (sin interfaz), 25 usuarios, rampa de 5/s, durante 1 minuto:
    locust -f carga/locustfile.py --headless -u 25 -r 5 -t 1m --csv carga/resultados/c5_25

Escenarios (plan EVA3 sección 7):
    C1 — Ver inventario:         GET /api/recursos/ con ?search= y ?page=
    C2 — Consultar disponibilidad: GET /api/disponibilidad/
    C3 — Crear y cancelar reserva: POST /api/reservas/ + PATCH
    C4 — Panel de alertas:       GET /api/alertas/ (el más pesado; solo encargado)
    C5 — Uso mixto:              todos los anteriores con distintos pesos @task(n)

Credenciales: las del fixture (ver docs/plan-eva3.md sección 8).
Se cargan desde variables de entorno para no subirlas al repo:
    SGIL_DOCENTE_USER   (default: docente@prueba.cl)
    SGIL_DOCENTE_PASS   (default: prueba123)
    SGIL_ENCARGADO_USER (default: encargado@prueba.cl)
    SGIL_ENCARGADO_PASS (default: prueba123)

La URL base se pasa con --host:
    locust -f carga/locustfile.py --host=https://sgil.onrender.com --headless ...
"""
import os
from datetime import date, timedelta

from locust import HttpUser, between, task


# ---------------------------------------------------------------------------
# Constantes de autenticación (desde variables de entorno o valores por defecto)
# ---------------------------------------------------------------------------

DOCENTE_USER = os.environ.get('SGIL_DOCENTE_USER', 'docente@prueba.cl')
DOCENTE_PASS = os.environ.get('SGIL_DOCENTE_PASS', 'prueba123')
ENCARGADO_USER = os.environ.get('SGIL_ENCARGADO_USER', 'encargado@prueba.cl')
ENCARGADO_PASS = os.environ.get('SGIL_ENCARGADO_PASS', 'prueba123')

# Fecha futura fija para las reservas de prueba (evita el error "fecha pasada").
FECHA_RESERVA = str(date.today() + timedelta(days=30))

# IDs de recurso/sala usados en C2 y C3. Ajustar según los datos cargados.
RECURSO_ID = int(os.environ.get('SGIL_RECURSO_ID', '1'))
SALA_ID = int(os.environ.get('SGIL_SALA_ID', '1'))


# ---------------------------------------------------------------------------
# Clase base: obtiene el token en on_start y lo agrega a todas las peticiones
# ---------------------------------------------------------------------------

class UsuarioSGIL(HttpUser):
    """Usuario simulado del SGIL.

    on_start: pide el token con POST /api/token/ y lo guarda en las cabeceras.
    Así cada petición siguiente ya lleva Authorization: Token <clave>.
    """

    # abstract = True: esta clase solo sirve de base para las de abajo. Sin esto,
    # Locust la usaría como un usuario más y fallaría con "No tasks defined on
    # UsuarioSGIL" al correr sin elegir clase (locust -f carga/locustfile.py ...).
    abstract = True

    # Espera entre 1 y 3 segundos entre tareas (simula uso humano real).
    wait_time = between(1, 3)
    # Credenciales a sobreescribir por cada subclase.
    _username = DOCENTE_USER
    _password = DOCENTE_PASS

    def on_start(self):
        """Se ejecuta una sola vez al inicio de cada usuario simulado.

        Pide el token al backend y lo guarda para usarlo en todas las peticiones.
        Si falla, el usuario se detiene (no tiene sentido seguir sin autenticarse).
        """
        # catch_response=True deja decidir a mano si la respuesta cuenta como
        # éxito o como error (sin eso, respuesta.failure() no existe).
        with self.client.post(
            '/api/token/',
            json={'username': self._username, 'password': self._password},
            name='/api/token/ [login]',
            catch_response=True,
        ) as respuesta:
            if respuesta.status_code != 200:
                # Si el login falla, se registra como error y se para este usuario.
                respuesta.failure(f'Login fallido para {self._username}: {respuesta.status_code}')
                return
            token = respuesta.json().get('token', '')
        # Agrega el token a todas las peticiones siguientes de este usuario.
        self.client.headers.update({'Authorization': f'Token {token}'})


# ---------------------------------------------------------------------------
# C1: Ver inventario — solo docente, escenario más frecuente
# ---------------------------------------------------------------------------

class UsuarioVerInventario(UsuarioSGIL):
    """C1: Docente que navega el inventario con búsqueda y paginación."""

    _username = DOCENTE_USER
    _password = DOCENTE_PASS

    @task(3)
    def listar_recursos(self):
        """GET /api/recursos/ — primera página del inventario."""
        self.client.get('/api/recursos/', name='/api/recursos/')

    @task(2)
    def buscar_recursos(self):
        """GET /api/recursos/?search=termometro — buscador del inventario."""
        self.client.get('/api/recursos/?search=termometro', name='/api/recursos/?search=')

    @task(1)
    def pagina_2(self):
        """GET /api/recursos/?page=2 — segunda página."""
        self.client.get('/api/recursos/?page=2', name='/api/recursos/?page=2')


# ---------------------------------------------------------------------------
# C2: Consultar disponibilidad
# ---------------------------------------------------------------------------

class UsuarioDisponibilidad(UsuarioSGIL):
    """C2: Docente que consulta la disponibilidad antes de reservar."""

    _username = DOCENTE_USER
    _password = DOCENTE_PASS

    @task
    def consultar_disponibilidad(self):
        """GET /api/disponibilidad/ con recurso, fecha y horario."""
        self.client.get(
            f'/api/disponibilidad/?recurso={RECURSO_ID}'
            f'&fecha={FECHA_RESERVA}&hora_inicio=08:30&hora_fin=10:00',
            name='/api/disponibilidad/',
        )


# ---------------------------------------------------------------------------
# C3: Crear y cancelar una reserva
# ---------------------------------------------------------------------------

class UsuarioReservas(UsuarioSGIL):
    """C3: Docente que crea y luego cancela una reserva."""

    _username = DOCENTE_USER
    _password = DOCENTE_PASS

    @task
    def crear_y_cancelar_reserva(self):
        """POST /api/reservas/ y luego PATCH para cancelarla."""
        datos = {
            'recurso': RECURSO_ID,
            'sala': SALA_ID,
            'cantidad': 1,
            'fecha': FECHA_RESERVA,
            'hora_inicio': '14:00',
            'hora_fin': '16:00',
            'asignatura': 'Prueba Locust',
        }
        respuesta = self.client.post('/api/reservas/', json=datos, name='/api/reservas/ [crear]')
        if respuesta.status_code == 201:
            reserva_id = respuesta.json().get('id')
            if reserva_id:
                self.client.patch(
                    f'/api/reservas/{reserva_id}/',
                    json={'cancelada': True},
                    name='/api/reservas/{id}/ [cancelar]',
                )


# ---------------------------------------------------------------------------
# C4: Panel de alertas (el más pesado — solo encargado)
# ---------------------------------------------------------------------------

class UsuarioAlertas(UsuarioSGIL):
    """C4: Encargado que consulta el panel de alertas (endpoint calculado)."""

    _username = ENCARGADO_USER
    _password = ENCARGADO_PASS

    @task(2)
    def ver_alertas(self):
        """GET /api/alertas/ — todas las alertas."""
        self.client.get('/api/alertas/', name='/api/alertas/')

    @task(1)
    def filtrar_alertas_reposicion(self):
        """GET /api/alertas/?tipo=reposicion — filtrar por tipo."""
        self.client.get('/api/alertas/?tipo=reposicion', name='/api/alertas/?tipo=')


# ---------------------------------------------------------------------------
# C5: Uso mixto (todos los escenarios con pesos @task)
# ---------------------------------------------------------------------------

class UsuarioMixto(UsuarioSGIL):
    """C5: Mezcla de acciones con distintos pesos, como en uso real.

    El inventario se consulta más que las reservas o las alertas.
    """

    _username = DOCENTE_USER
    _password = DOCENTE_PASS

    @task(5)
    def listar_recursos(self):
        self.client.get('/api/recursos/', name='/api/recursos/')

    @task(3)
    def buscar_recursos(self):
        self.client.get('/api/recursos/?search=multi', name='/api/recursos/?search=')

    @task(2)
    def consultar_disponibilidad(self):
        self.client.get(
            f'/api/disponibilidad/?recurso={RECURSO_ID}'
            f'&fecha={FECHA_RESERVA}&hora_inicio=08:30&hora_fin=10:00',
            name='/api/disponibilidad/',
        )

    @task(1)
    def listar_mis_reservas(self):
        self.client.get('/api/reservas/', name='/api/reservas/')
