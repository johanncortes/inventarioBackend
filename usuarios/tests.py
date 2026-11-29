"""
Tests de la app usuarios (EVA3 J5): login con token, /api/usuarios/yo/ y permisos por rol.

Cada test corre en una base de prueba vacía (test_sgil_db) que Django crea y borra solo.
Cómo correrlos:
    python manage.py test usuarios                       # todos los de esta app
    python manage.py test usuarios.tests.TokenTests      # solo una clase

- TokenTests ............ POST /api/token/ (login del front).
- YoTests ............... GET /api/usuarios/yo/ devuelve el rol (el front arma el menú con él).
- PermisosUsuariosTests . solo el encargado lista y crea usuarios (HU-15, RNF-03).
"""
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Perfil


def crear_usuario(correo, rol, nombre='Usuario de prueba'):
    """Crea un usuario con su Perfil (rol). En el SGIL el username es el correo."""
    usuario = User.objects.create_user(username=correo, email=correo, password='prueba123', first_name=nombre)
    Perfil.objects.create(usuario=usuario, rol=rol)
    return usuario


class TokenTests(APITestCase):
    """POST /api/token/ con username (el correo) y password → {"token": "..."}."""

    URL = '/api/token/'

    @classmethod
    def setUpTestData(cls):
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)

    def test_login_correcto_entrega_el_token(self):
        """Con la clave correcta responde 200 y el token es el que quedó guardado para ese usuario."""
        respuesta = self.client.post(self.URL, {'username': 'docente@prueba.cl', 'password': 'prueba123'})

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn('token', respuesta.data)
        self.assertEqual(respuesta.data['token'], Token.objects.get(user=self.docente).key)

    def test_clave_mala_no_entrega_token(self):
        """Con una clave incorrecta responde 400 y no entrega token."""
        respuesta = self.client.post(self.URL, {'username': 'docente@prueba.cl', 'password': 'clave-mala'})

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn('token', respuesta.data)

    def test_usuario_desactivado_no_entrega_token(self):
        """Un usuario desactivado no puede iniciar sesión (CA-15.3)."""
        self.docente.is_active = False
        self.docente.save()

        respuesta = self.client.post(self.URL, {'username': 'docente@prueba.cl', 'password': 'prueba123'})

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)


class YoTests(APITestCase):
    """GET /api/usuarios/yo/: datos y rol del usuario conectado."""

    URL = '/api/usuarios/yo/'

    @classmethod
    def setUpTestData(cls):
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE, nombre='Ana Morales')
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)

    def entrar_con_token(self, correo):
        """Hace lo mismo que el front: pide el token y lo manda en el encabezado Authorization."""
        respuesta = self.client.post('/api/token/', {'username': correo, 'password': 'prueba123'})
        # credentials() agrega el encabezado a todas las peticiones siguientes del test.
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + respuesta.data['token'])

    def test_yo_devuelve_el_rol_del_docente(self):
        self.entrar_con_token('docente@prueba.cl')

        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['rol'], Perfil.DOCENTE)
        self.assertEqual(respuesta.data['correo'], 'docente@prueba.cl')
        self.assertEqual(respuesta.data['nombre'], 'Ana Morales')
        # La contraseña nunca se muestra (write_only en el serializer).
        self.assertNotIn('contrasena', respuesta.data)

    def test_yo_devuelve_el_rol_del_encargado(self):
        self.entrar_con_token('encargado@prueba.cl')

        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.data['rol'], Perfil.ENCARGADO)

    def test_yo_sin_token_403(self):
        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)


class PermisosUsuariosTests(APITestCase):
    """Solo el encargado puede listar y crear usuarios (EsEncargado, usuarios/permisos.py)."""

    URL = '/api/usuarios/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        cls.departamento = crear_usuario('departamento@prueba.cl', Perfil.DEPARTAMENTO)

    def usuario_nuevo(self):
        """Datos de un usuario nuevo, con los nombres de campo del front."""
        return {'nombre': 'Prof. Nuevo', 'correo': 'nuevo@prueba.cl', 'rol': Perfil.DOCENTE,
                'contrasena': 'clave-segura-123'}

    def test_encargado_lista_usuarios(self):
        # force_authenticate: entra como ese usuario sin pedir token (el token se prueba en TokenTests).
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['count'], 3)

    def test_encargado_crea_usuario_201(self):
        """Se crean el User y su Perfil con el rol, y la contraseña queda encriptada."""
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.post(self.URL, self.usuario_nuevo())

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        nuevo = User.objects.get(username='nuevo@prueba.cl')
        self.assertEqual(nuevo.perfil.rol, Perfil.DOCENTE)
        self.assertTrue(nuevo.check_password('clave-segura-123'))
        self.assertNotIn('contrasena', respuesta.data)

    def test_docente_no_lista_ni_crea_usuarios_403(self):
        self.client.force_authenticate(self.docente)

        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(self.URL, self.usuario_nuevo()).status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(User.objects.filter(username='nuevo@prueba.cl').exists())

    def test_departamento_no_lista_ni_crea_usuarios_403(self):
        self.client.force_authenticate(self.departamento)

        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(self.URL, self.usuario_nuevo()).status_code, status.HTTP_403_FORBIDDEN)

    def test_sin_sesion_403(self):
        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_403_FORBIDDEN)
