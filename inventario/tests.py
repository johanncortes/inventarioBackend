"""
Tests de la app inventario (EVA3).

Cada test corre en una base de prueba vacía (test_sgil_db) que Django crea y
borra solo; por eso los datos se crean aquí y no se usan los fixtures.
Cómo correrlos:
    python manage.py test inventario                          # todos los de esta app
    python manage.py test inventario.tests.ImportarRecursosTests   # solo una clase

- ImportarRecursosTests: POST /api/recursos/importar/ (J4, HU-16).
"""
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from usuarios.models import Perfil

from .models import Categoria, Recurso, Sala, Torre, Unidad


def crear_usuario(correo, rol):
    """Crea un usuario con su Perfil (rol). En el SGIL el username es el correo."""
    usuario = User.objects.create_user(username=correo, email=correo, password='prueba123')
    Perfil.objects.create(usuario=usuario, rol=rol)
    return usuario


class ImportarRecursosTests(APITestCase):
    """POST /api/recursos/importar/: crea una tanda de recursos o ninguno (J4)."""

    URL = '/api/recursos/importar/'

    @classmethod
    def setUpTestData(cls):
        """Datos que comparten todos los tests de la clase (se crean una sola vez)."""
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        cls.categoria = Categoria.objects.create(nombre='BALANZAS', descripcion='Balanzas del laboratorio')
        torre = Torre.objects.create(letra='B')
        cls.sala = Sala.objects.create(torre=torre, numero='206')   # save() arma el código "B206"

    def tanda_valida(self):
        """Dos filas inventadas, como las que arma el front desde la planilla:
        una con n° de serie (unidades) y otra por cantidad."""
        return {'recursos': [
            {'fila': 5, 'nombre': 'Balanza digital', 'categoria': self.categoria.id, 'sala': self.sala.id,
             'bodega': 'Sala', 'mueble': 'Sin mueble', 'marca': 'Ohaus', 'unidades': ['BAL-01', 'BAL-02']},
            {'fila': 6, 'nombre': 'Juego de pesas', 'categoria': self.categoria.id, 'sala': self.sala.id,
             'bodega': 'Sala', 'mueble': 'Sin mueble', 'cantidad_disponible': 4},
        ]}

    def test_encargado_importa_la_tanda_201(self):
        """El encargado crea los 2 recursos y las 2 unidades de la balanza."""
        # force_authenticate: el test entra como ese usuario sin pedir token
        # (el login con token se prueba en los tests de usuarios).
        self.client.force_authenticate(self.encargado)

        # format='json': manda el cuerpo como JSON (las unidades son una lista).
        respuesta = self.client.post(self.URL, self.tanda_valida(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(respuesta.data, {'recursos_creados': 2, 'unidades_creadas': 2})
        self.assertEqual(Recurso.objects.count(), 2)
        balanza = Recurso.objects.get(nombre='Balanza digital')
        self.assertEqual(balanza.obtener_cantidad_total(), 2)
        self.assertEqual(sorted(balanza.unidades.values_list('numero', flat=True)), ['BAL-01', 'BAL-02'])
        self.assertEqual(Recurso.objects.get(nombre='Juego de pesas').cantidad_disponible, 4)

    def test_docente_no_puede_importar_403(self):
        """Solo el encargado importa: el docente recibe 403 y no se crea nada."""
        self.client.force_authenticate(self.docente)

        respuesta = self.client.post(self.URL, self.tanda_valida(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Recurso.objects.count(), 0)

    def test_sin_sesion_403(self):
        """Sin sesión ni token también responde 403 (IsAuthenticated de settings.py)."""
        respuesta = self.client.post(self.URL, self.tanda_valida(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    def test_una_fila_mala_da_400_y_no_guarda_nada(self):
        """Si UNA fila tiene errores no se guarda ninguna, ni siquiera las buenas."""
        self.client.force_authenticate(self.encargado)
        tanda = self.tanda_valida()
        # Tercera fila con errores: sin nombre, categoría que no existe y n° de serie
        # repetido (con otra mayúscula, que igual cuenta como repetido).
        tanda['recursos'].append(
            {'fila': 9, 'nombre': '', 'categoria': 999, 'sala': self.sala.id,
             'bodega': 'Sala', 'mueble': 'Sin mueble', 'unidades': ['X-1', 'x-1']}
        )

        respuesta = self.client.post(self.URL, tanda, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        # Se informa solo la fila mala, con el número de fila del Excel y sus 3 errores.
        self.assertEqual(len(respuesta.data['errores']), 1)
        error = respuesta.data['errores'][0]
        self.assertEqual(error['fila'], 9)
        self.assertIn('nombre', error['errores'])
        self.assertIn('categoria', error['errores'])
        self.assertIn('unidades', error['errores'])
        # Lo más importante: las dos filas buenas tampoco quedaron guardadas.
        self.assertEqual(Recurso.objects.count(), 0)
        self.assertEqual(Unidad.objects.count(), 0)

    def test_sin_lista_de_recursos_da_400(self):
        """Un cuerpo sin "recursos" (o con la lista vacía) responde 400."""
        self.client.force_authenticate(self.encargado)

        self.assertEqual(self.client.post(self.URL, {}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(self.URL, {'recursos': []}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)
