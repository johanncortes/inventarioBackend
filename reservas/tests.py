"""
Tests de la app reservas (EVA3 — M1 y M2).

Qué se prueba:
  M1 - Tests de reservas:
    - Sin sesión → 403 en GET /api/reservas/
    - Docente crea una reserva → 201
    - Docente no ve las reservas de otro docente
    - No se puede reservar más unidades de las disponibles → 400
    - Cancelar una reserva con PATCH → cancelada=True
  M2 - Tests de /api/disponibilidad/:
    - Sin sesión → 403
    - Parámetros faltantes → 400
    - Recurso inexistente → 404
    - Responde unidades_disponibles y salas_libres correctamente
    - hora_fin <= hora_inicio → 400

Cómo correr solo estos tests:
    python manage.py test reservas

¿Por qué APITestCase y no TestCase?
APITestCase es de DRF y ya incluye el cliente HTTP de Django REST Framework,
que maneja bien la autenticación por sesión y por token.
"""
import datetime

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from inventario.models import Categoria, Recurso, Sala, Torre
from usuarios.models import Perfil

from .models import Reserva


# ---------------------------------------------------------------------------
# Helpers: se crean una sola vez para todos los tests del módulo
# ---------------------------------------------------------------------------

def crear_usuario(username, rol, password='prueba123'):
    """Crea un User con su Perfil de rol dado."""
    user = User.objects.create_user(
        username=username,
        password=password,
        first_name=username.capitalize(),
    )
    Perfil.objects.create(usuario=user, rol=rol)
    return user


def crear_inventario():
    """Crea la infraestructura mínima: torre, sala, categoría y recurso con 10 disponibles."""
    torre = Torre.objects.create(letra='B')
    sala = Sala.objects.create(torre=torre, numero='307')
    categoria = Categoria.objects.create(
        nombre='Instrumento',
        descripcion='Instrumento de medición',
        usa_stock_minimo=False,
        usa_numero_serie=False,
    )
    recurso = Recurso.objects.create(
        nombre='Termómetro digital',
        categoria=categoria,
        sala=sala,
        bodega='Bodega 1',
        mueble='Mueble 1',
        cantidad_disponible=10,
    )
    return sala, recurso


# ---------------------------------------------------------------------------
# M1: Tests de reservas
# ---------------------------------------------------------------------------

class TestsReservasSinSesion(APITestCase):
    """Sin sesión → 403 en todos los endpoints de reservas."""

    def test_listar_reservas_sin_sesion_da_403(self):
        """GET /api/reservas/ sin autenticar devuelve 403 (Forbidden)."""
        respuesta = self.client.get('/api/reservas/')
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    def test_crear_reserva_sin_sesion_da_403(self):
        """POST /api/reservas/ sin autenticar devuelve 403."""
        respuesta = self.client.post('/api/reservas/', {})
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)


class TestsDocenteCreaReserva(APITestCase):
    """Docente autenticado puede crear su propia reserva."""

    def setUp(self):
        """Crea el docente y el inventario antes de cada test."""
        self.docente = crear_usuario('ana.morales', Perfil.DOCENTE)
        self.sala, self.recurso = crear_inventario()
        self.client.force_authenticate(user=self.docente)

    def test_docente_crea_reserva_da_201(self):
        """POST /api/reservas/ con datos válidos devuelve 201 y la reserva queda en la base."""
        datos = {
            'recurso': self.recurso.pk,
            'sala': self.sala.pk,
            'cantidad': 2,
            'fecha': '2030-06-15',
            'hora_inicio': '08:30',
            'hora_fin': '10:00',
            'asignatura': 'Química I',
        }
        respuesta = self.client.post('/api/reservas/', datos)
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        # La reserva se guardó y el docente es el conectado (no el enviado en el body).
        self.assertEqual(Reserva.objects.count(), 1)
        self.assertEqual(Reserva.objects.first().docente, self.docente)

    def test_docente_no_puede_reservar_sin_fecha(self):
        """POST sin fecha devuelve 400."""
        datos = {
            'recurso': self.recurso.pk,
            'cantidad': 1,
            'hora_inicio': '08:30',
            'hora_fin': '10:00',
        }
        respuesta = self.client.post('/api/reservas/', datos)
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)


class TestsDocenteSoloVeSusReservas(APITestCase):
    """El docente no ve las reservas de otros docentes."""

    def setUp(self):
        self.docente1 = crear_usuario('docente1', Perfil.DOCENTE)
        self.docente2 = crear_usuario('docente2', Perfil.DOCENTE)
        self.sala, self.recurso = crear_inventario()

        # Crear una reserva a nombre del docente1.
        self.reserva_docente1 = Reserva.objects.create(
            docente=self.docente1,
            recurso=self.recurso,
            sala=self.sala,
            cantidad=1,
            fecha=datetime.date(2030, 6, 15),
            hora_inicio=datetime.time(8, 30),
            hora_fin=datetime.time(10, 0),
        )

    def test_docente2_no_ve_reserva_de_docente1(self):
        """El docente2 lista sus reservas y el resultado está vacío."""
        self.client.force_authenticate(user=self.docente2)
        respuesta = self.client.get('/api/reservas/')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        # La paginación envuelve los resultados en 'results'.
        resultados = respuesta.data.get('results', respuesta.data)
        self.assertEqual(len(resultados), 0)

    def test_encargado_ve_todas_las_reservas(self):
        """El encargado lista todas las reservas (ve la del docente1)."""
        encargado = crear_usuario('encargado', Perfil.ENCARGADO)
        self.client.force_authenticate(user=encargado)
        respuesta = self.client.get('/api/reservas/')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        resultados = respuesta.data.get('results', respuesta.data)
        self.assertEqual(len(resultados), 1)


class TestsValidacionDisponibilidad(APITestCase):
    """No se puede reservar más unidades de las disponibles."""

    def setUp(self):
        self.docente = crear_usuario('docente.test', Perfil.DOCENTE)
        self.sala, self.recurso = crear_inventario()
        # El recurso tiene 10 disponibles; ya hay una reserva de 8.
        Reserva.objects.create(
            docente=self.docente,
            recurso=self.recurso,
            sala=self.sala,
            cantidad=8,
            fecha=datetime.date(2030, 6, 15),
            hora_inicio=datetime.time(8, 30),
            hora_fin=datetime.time(10, 0),
        )
        self.client.force_authenticate(user=self.docente)

    def test_reservar_mas_de_lo_disponible_da_400(self):
        """Pedir más unidades de las libres devuelve 400 con mensaje claro."""
        datos = {
            'recurso': self.recurso.pk,
            'sala': self.sala.pk,
            'cantidad': 5,          # solo quedan 2 libres (10 - 8 = 2)
            'fecha': '2030-06-15',
            'hora_inicio': '09:00',  # se cruza con la reserva existente
            'hora_fin': '11:00',
        }
        respuesta = self.client.post('/api/reservas/', datos)
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cantidad', respuesta.data)

    def test_reservar_lo_disponible_exacto_da_201(self):
        """Pedir exactamente las unidades libres (2) devuelve 201."""
        datos = {
            'recurso': self.recurso.pk,
            'sala': self.sala.pk,
            'cantidad': 2,
            'fecha': '2030-06-15',
            'hora_inicio': '09:00',
            'hora_fin': '11:00',
        }
        respuesta = self.client.post('/api/reservas/', datos)
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)


class TestsCancelarReserva(APITestCase):
    """El docente puede cancelar su propia reserva con PATCH."""

    def setUp(self):
        self.docente = crear_usuario('cancela.test', Perfil.DOCENTE)
        self.sala, self.recurso = crear_inventario()
        self.reserva = Reserva.objects.create(
            docente=self.docente,
            recurso=self.recurso,
            sala=self.sala,
            cantidad=1,
            fecha=datetime.date(2030, 7, 1),
            hora_inicio=datetime.time(10, 0),
            hora_fin=datetime.time(12, 0),
        )
        self.client.force_authenticate(user=self.docente)

    def test_cancelar_reserva_propia_da_200(self):
        """PATCH /api/reservas/{id}/ con {cancelada: true} cancela la reserva."""
        respuesta = self.client.patch(
            f'/api/reservas/{self.reserva.pk}/',
            {'cancelada': True},
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.reserva.refresh_from_db()
        self.assertTrue(self.reserva.cancelada)

    def test_docente2_no_puede_cancelar_reserva_ajena(self):
        """Otro docente no puede cancelar una reserva que no es suya → 404.

        Es 404 y no 403 a propósito: el queryset del docente solo tiene SUS
        reservas, así que para él la de otro "no existe" (ni siquiera se le
        confirma que existe). Así lo documenta el README (sección 5.3).
        """
        otro = crear_usuario('otro.docente', Perfil.DOCENTE)
        self.client.force_authenticate(user=otro)
        respuesta = self.client.patch(
            f'/api/reservas/{self.reserva.pk}/',
            {'cancelada': True},
        )
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)
        # Y la reserva sigue activa
        self.reserva.refresh_from_db()
        self.assertFalse(self.reserva.cancelada)


# ---------------------------------------------------------------------------
# M2: Tests de /api/disponibilidad/
# ---------------------------------------------------------------------------

class TestsDisponibilidadSinSesion(APITestCase):
    """Sin sesión → 403."""

    def test_disponibilidad_sin_sesion_da_403(self):
        respuesta = self.client.get('/api/disponibilidad/')
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)


class TestsDisponibilidadParametros(APITestCase):
    """Validación de parámetros obligatorios."""

    def setUp(self):
        self.docente = crear_usuario('param.test', Perfil.DOCENTE)
        self.client.force_authenticate(user=self.docente)

    def test_sin_parametros_da_400(self):
        """GET sin parámetros devuelve 400 con los 4 errores."""
        respuesta = self.client.get('/api/disponibilidad/')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('recurso', respuesta.data)
        self.assertIn('fecha', respuesta.data)
        self.assertIn('hora_inicio', respuesta.data)
        self.assertIn('hora_fin', respuesta.data)

    def test_recurso_inexistente_da_404(self):
        """Recurso que no existe → 404."""
        respuesta = self.client.get(
            '/api/disponibilidad/?recurso=9999&fecha=2030-06-15'
            '&hora_inicio=08:30&hora_fin=10:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)

    def test_hora_fin_antes_de_inicio_da_400(self):
        """hora_fin <= hora_inicio → 400."""
        _, recurso = crear_inventario()
        respuesta = self.client.get(
            f'/api/disponibilidad/?recurso={recurso.pk}&fecha=2030-06-15'
            '&hora_inicio=10:00&hora_fin=08:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('hora_fin', respuesta.data)


class TestsDisponibilidadCalculo(APITestCase):
    """Calcula correctamente unidades disponibles y salas libres."""

    def setUp(self):
        self.docente = crear_usuario('calculo.test', Perfil.DOCENTE)
        self.sala, self.recurso = crear_inventario()
        self.client.force_authenticate(user=self.docente)

    def test_sin_reservas_devuelve_total_disponible(self):
        """Sin reservas previas, unidades_disponibles = cantidad_disponible del recurso."""
        respuesta = self.client.get(
            f'/api/disponibilidad/?recurso={self.recurso.pk}'
            '&fecha=2030-06-15&hora_inicio=08:30&hora_fin=10:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['unidades_disponibles'], 10)

    def test_con_reservas_descuenta_las_ocupadas(self):
        """Con 7 unidades ya reservadas en ese horario, disponibles = 10 - 7 = 3."""
        Reserva.objects.create(
            docente=self.docente,
            recurso=self.recurso,
            sala=self.sala,
            cantidad=7,
            fecha=datetime.date(2030, 6, 15),
            hora_inicio=datetime.time(8, 30),
            hora_fin=datetime.time(10, 0),
        )
        respuesta = self.client.get(
            f'/api/disponibilidad/?recurso={self.recurso.pk}'
            '&fecha=2030-06-15&hora_inicio=08:30&hora_fin=10:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['unidades_disponibles'], 3)

    def test_devuelve_salas_libres(self):
        """La respuesta incluye el campo salas_libres como lista."""
        respuesta = self.client.get(
            f'/api/disponibilidad/?recurso={self.recurso.pk}'
            '&fecha=2030-06-15&hora_inicio=08:30&hora_fin=10:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn('salas_libres', respuesta.data)
        self.assertIsInstance(respuesta.data['salas_libres'], list)

    def test_sala_ocupada_no_aparece_en_salas_libres(self):
        """Una sala que ya tiene reserva en ese horario no aparece en salas_libres."""
        # Crear una segunda sala y reservarla.
        sala2 = Sala.objects.create(torre=self.sala.torre, numero='308')
        Reserva.objects.create(
            docente=self.docente,
            recurso=self.recurso,
            sala=sala2,
            cantidad=1,
            fecha=datetime.date(2030, 6, 15),
            hora_inicio=datetime.time(8, 30),
            hora_fin=datetime.time(10, 0),
        )
        respuesta = self.client.get(
            f'/api/disponibilidad/?recurso={self.recurso.pk}'
            '&fecha=2030-06-15&hora_inicio=08:30&hora_fin=10:00'
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        # B308 está reservada: no debe aparecer en salas_libres.
        self.assertNotIn('B308', respuesta.data['salas_libres'])
