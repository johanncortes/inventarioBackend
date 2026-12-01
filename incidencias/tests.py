"""
Tests de la app incidencias (EVA3 D1 y D2): incidencias (registro, estado y permisos por rol)
y alertas calculadas de /api/alertas/.

Cada test corre en una base de prueba vacía (test_sgil_db) que Django crea y
borra solo; por eso los datos se crean aquí y no se usan los fixtures.
Cómo correrlos:
    python manage.py test incidencias                                  # todos los de esta app
    python manage.py test incidencias.tests.RegistrarIncidenciaTests   # solo una clase

- RegistrarIncidenciaTests: POST /api/incidencias/ responde 201 y la incidencia nace
  pendiente, con fecha y quien la registra puestos por el sistema (HU-04, HU-10, CA-04.3).
- EstadoIncidenciaTests: PATCH /api/incidencias/{id}/ — el docente no puede cambiar el
  estado y el encargado solo lo hace avanzar, nunca retroceder (HU-10, RNF-03).
- DepartamentoIncidenciasTests: el departamento ve las incidencias, pero no las registra
  ni les cambia el estado (PermisoIncidencias, RNF-03).
- AlertasTests: GET /api/alertas/ — un insumo bajo su stock mínimo aparece en reposición
  y uno sobre el mínimo no; reparación, mantención, contador, la alerta que desaparece al
  reponer y un tipo que no existe → 400 (HU-09, RF-04, CA-05.1, CA-05.2, CA-05.3).
- PermisosAlertasTests: el departamento ve las alertas; el docente y quien no tiene sesión
  reciben 403 (CA-05.4, RNF-03).
"""
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from inventario.models import (
    DANADO,
    DISPONIBLE,
    EN_MANTENCION,
    Categoria,
    Recurso,
    Sala,
    Torre,
    Unidad,
)
from usuarios.models import Perfil

from .models import Incidencia


def crear_usuario(correo, rol):
    """Crea un usuario con su Perfil (rol). En el SGIL el username es el correo."""
    usuario = User.objects.create_user(username=correo, email=correo, password='prueba123')
    Perfil.objects.create(usuario=usuario, rol=rol)
    return usuario


def crear_multimetro_con_unidad():
    """Crea un multímetro en la sala B307 con una unidad (FLK-0001). Devuelve (recurso, unidad)."""
    categoria = Categoria.objects.create(nombre='Instrumento', descripcion='Instrumentos de medición',
                                         usa_numero_serie=True)
    sala = Sala.objects.create(torre=Torre.objects.create(letra='B'), numero='307')
    recurso = Recurso.objects.create(nombre='Multímetro', categoria=categoria, sala=sala,
                                     bodega='Bodega 1', mueble='Mueble 2')
    unidad = Unidad.objects.create(recurso=recurso, numero='FLK-0001')
    return recurso, unidad


class RegistrarIncidenciaTests(APITestCase):
    """POST /api/incidencias/: el encargado registra y el sistema pone fecha, usuario y estado."""

    URL = '/api/incidencias/'

    @classmethod
    def setUpTestData(cls):
        """Datos que comparten todos los tests de la clase (se crean una sola vez)."""
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        # El docente presente tiene que tener rol docente: el campo usa
        # limit_choices_to y no acepta usuarios con otro rol.
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        cls.recurso, cls.unidad = crear_multimetro_con_unidad()

    def incidencia_nueva(self):
        """Datos de una incidencia nueva, como los manda el formulario del front."""
        return {
            'recurso': self.recurso.id,
            'unidad': self.unidad.id,
            'descripcion': 'Punta de prueba rota durante la medición',
            'docente_presente': self.docente.id,
            'hay_afectados': False,
            'detalle_afectados': '',
        }

    def test_encargado_registra_incidencia_201(self):
        """El encargado registra la incidencia y la respuesta trae los nombres del recurso y la unidad."""
        # force_authenticate: el test entra como ese usuario sin pedir token
        # (el login con token se prueba en los tests de usuarios).
        self.client.force_authenticate(self.encargado)

        # format='json': manda el cuerpo como JSON (hay un booleano y puede haber null).
        respuesta = self.client.post(self.URL, self.incidencia_nueva(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Incidencia.objects.count(), 1)
        self.assertEqual(respuesta.data['recurso_nombre'], 'Multímetro')
        self.assertEqual(respuesta.data['unidad_numero'], 'FLK-0001')
        # El docente no tiene nombre, así que nombre_de() devuelve su username (el correo).
        self.assertEqual(respuesta.data['docente_presente_nombre'], self.docente.username)

    def test_nace_pendiente_aunque_manden_otro_estado(self):
        """Aunque el POST diga "resuelta", la incidencia nace pendiente (CA-04.3, HU-10)."""
        self.client.force_authenticate(self.encargado)
        datos = self.incidencia_nueva()
        datos['estado'] = 'resuelta'

        respuesta = self.client.post(self.URL, datos, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(respuesta.data['estado'], Incidencia.PENDIENTE)
        # También se revisa lo que quedó guardado en la base, no solo la respuesta.
        self.assertEqual(Incidencia.objects.get().estado, Incidencia.PENDIENTE)

    def test_guarda_sola_la_fecha_y_quien_la_registra(self):
        """registrada_por es el usuario conectado aunque se mande otro id (perform_create, HU-10)."""
        self.client.force_authenticate(self.encargado)
        datos = self.incidencia_nueva()
        # Se intenta registrar la incidencia a nombre del docente: se ignora (read_only_fields).
        datos['registrada_por'] = self.docente.id

        respuesta = self.client.post(self.URL, datos, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        incidencia = Incidencia.objects.get()
        self.assertEqual(incidencia.registrada_por, self.encargado)
        # auto_now_add: Django puso la fecha y hora al crearla.
        self.assertIsNotNone(incidencia.fecha)

    def test_registrar_no_cambia_el_estado_de_la_unidad(self):
        """El estado de la unidad se cambia aparte, desde su ficha, no desde la incidencia (CA-04.3)."""
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.post(self.URL, self.incidencia_nueva(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        # refresh_from_db vuelve a leer la unidad desde la base.
        self.unidad.refresh_from_db()
        self.assertEqual(self.unidad.estado, DISPONIBLE)

    def test_docente_no_registra_incidencia_403(self):
        """El docente no puede registrar incidencias: 403 y no se guarda nada (RNF-03)."""
        self.client.force_authenticate(self.docente)

        respuesta = self.client.post(self.URL, self.incidencia_nueva(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Incidencia.objects.count(), 0)

    def test_sin_sesion_403(self):
        """Sin sesión ni token responde 403 (la primera autenticación de settings.py es la de sesión)."""
        respuesta = self.client.post(self.URL, self.incidencia_nueva(), format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Incidencia.objects.count(), 0)


class EstadoIncidenciaTests(APITestCase):
    """PATCH /api/incidencias/{id}/: quién puede cambiar el estado y hacia dónde.

    El flujo es pendiente → en revisión → resuelta, sin retroceder
    (TRANSICIONES_VALIDAS y validate_estado en incidencias/serializers.py).
    """

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        recurso, unidad = crear_multimetro_con_unidad()
        # Se crea directo en la base (sin la API): nace pendiente por el default del modelo.
        cls.incidencia = Incidencia.objects.create(recurso=recurso, unidad=unidad,
                                                   descripcion='Pantalla sin lectura',
                                                   registrada_por=cls.encargado)

    def url(self):
        """URL del detalle de la incidencia del test."""
        return f'/api/incidencias/{self.incidencia.id}/'

    def test_docente_no_puede_cambiar_el_estado_403(self):
        """El docente recibe 403 al cambiar el estado (y tampoco puede verla); el estado no cambia."""
        self.client.force_authenticate(self.docente)

        respuesta = self.client.patch(self.url(), {'estado': Incidencia.EN_REVISION}, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(self.url()).status_code, status.HTTP_403_FORBIDDEN)
        # Se vuelve a leer desde la base para comprobar que sigue pendiente.
        self.incidencia.refresh_from_db()
        self.assertEqual(self.incidencia.estado, Incidencia.PENDIENTE)

    def test_encargado_avanza_de_pendiente_a_en_revision_200(self):
        """El encargado sí puede avanzar el estado al siguiente paso."""
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.patch(self.url(), {'estado': Incidencia.EN_REVISION}, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.incidencia.refresh_from_db()
        self.assertEqual(self.incidencia.estado, Incidencia.EN_REVISION)

    def test_no_se_puede_retroceder_el_estado_400(self):
        """Una incidencia resuelta no puede volver a pendiente: 400 con el error en "estado"."""
        # Se deja resuelta directo en la base para partir desde ese estado.
        self.incidencia.estado = Incidencia.RESUELTA
        self.incidencia.save()
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.patch(self.url(), {'estado': Incidencia.PENDIENTE}, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('estado', respuesta.data)
        self.incidencia.refresh_from_db()
        self.assertEqual(self.incidencia.estado, Incidencia.RESUELTA)


class DepartamentoIncidenciasTests(APITestCase):
    """El departamento solo lee incidencias: GET sí, POST y PATCH no (incidencias/permisos.py)."""

    URL = '/api/incidencias/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.departamento = crear_usuario('departamento@prueba.cl', Perfil.DEPARTAMENTO)
        cls.recurso, unidad = crear_multimetro_con_unidad()
        cls.incidencia = Incidencia.objects.create(recurso=cls.recurso, unidad=unidad,
                                                   descripcion='Pantalla sin lectura',
                                                   registrada_por=cls.encargado)

    def setUp(self):
        """setUp corre antes de CADA test: todos entran como departamento."""
        self.client.force_authenticate(self.departamento)

    def test_departamento_lista_y_ve_incidencias_200(self):
        """Puede ver la lista (paginada) y el detalle de una incidencia."""
        respuesta_lista = self.client.get(self.URL)
        respuesta_detalle = self.client.get(f'{self.URL}{self.incidencia.id}/')

        self.assertEqual(respuesta_lista.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta_lista.data['count'], 1)
        self.assertEqual(respuesta_detalle.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta_detalle.data['descripcion'], 'Pantalla sin lectura')

    def test_departamento_no_registra_incidencia_403(self):
        """POST responde 403 y sigue habiendo una sola incidencia."""
        respuesta = self.client.post(self.URL, {
            'recurso': self.recurso.id, 'descripcion': 'Otra incidencia', 'hay_afectados': False,
        }, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Incidencia.objects.count(), 1)

    def test_departamento_no_cambia_el_estado_403(self):
        """PATCH responde 403 y la incidencia sigue pendiente."""
        respuesta = self.client.patch(f'{self.URL}{self.incidencia.id}/',
                                      {'estado': Incidencia.EN_REVISION}, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.incidencia.refresh_from_db()
        self.assertEqual(self.incidencia.estado, Incidencia.PENDIENTE)


def nombres(respuesta):
    """Lista con el nombre del recurso de cada alerta de la página (campo "results")."""
    lista = []
    for alerta in respuesta.data['results']:
        lista.append(alerta['recurso_nombre'])
    return lista


class AlertasTests(APITestCase):
    """GET /api/alertas/: alertas calculadas desde el inventario (incidencias/alertas.py).

    Las alertas no se guardan en la base: se calculan en cada petición. Con los datos
    de abajo salen 3 alertas: reposición de los guantes y reparación y mantención del multímetro.
    """

    URL = '/api/alertas/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)

        # Multímetro con 3 unidades: una dañada, una en mantención y una disponible.
        cls.multimetro, unidad = crear_multimetro_con_unidad()
        unidad.estado = DANADO
        unidad.save()
        Unidad.objects.create(recurso=cls.multimetro, numero='FLK-0002', estado=EN_MANTENCION)
        Unidad.objects.create(recurso=cls.multimetro, numero='FLK-0003', estado=DISPONIBLE)

        # Se usa la misma sala del multímetro: la letra de la torre no se puede repetir.
        sala = cls.multimetro.sala
        insumos = Categoria.objects.create(nombre='Insumo', descripcion='Material que se gasta',
                                           usa_stock_minimo=True)
        # Guantes: 3 disponibles y mínimo 5 → bajo el mínimo, necesita reposición.
        cls.guantes = Recurso.objects.create(nombre='Guantes de nitrilo', categoria=insumos, sala=sala,
                                             bodega='Bodega 1', mueble='Mueble 1',
                                             cantidad_disponible=3, stock_minimo=5)
        # Alcohol: 20 disponibles y mínimo 5 → sobre el mínimo, sin alerta.
        Recurso.objects.create(nombre='Alcohol gel', categoria=insumos, sala=sala,
                               bodega='Bodega 1', mueble='Mueble 1',
                               cantidad_disponible=20, stock_minimo=5)
        # Mesón: 0 disponibles, pero sin stock mínimo → no se repone, sin alerta.
        mobiliario = Categoria.objects.create(nombre='Mobiliario', descripcion='Muebles del laboratorio')
        Recurso.objects.create(nombre='Mesón', categoria=mobiliario, sala=sala,
                               bodega='Sala', mueble='Sin mueble', cantidad_disponible=0)

    def setUp(self):
        """Todos los tests de esta clase entran como encargado."""
        self.client.force_authenticate(self.encargado)

    def test_insumo_bajo_el_stock_minimo_aparece(self):
        """Los guantes (3 de mínimo 5) aparecen en reposición con sus cantidades (HU-09)."""
        # El segundo argumento de get() se manda como query string: ?tipo=reposicion
        respuesta = self.client.get(self.URL, {'tipo': 'reposicion'})

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(nombres(respuesta), ['Guantes de nitrilo'])
        alerta = respuesta.data['results'][0]
        self.assertEqual(alerta['stock_actual'], 3)
        self.assertEqual(alerta['stock_minimo'], 5)
        self.assertEqual(alerta['cantidad_afectada'], 2)  # faltan 2 para llegar al mínimo

    def test_insumo_sobre_el_stock_minimo_no_aparece(self):
        """El alcohol (20 de mínimo 5) no aparece ni en reposición ni en la lista completa."""
        respuesta_reposicion = self.client.get(self.URL, {'tipo': 'reposicion'})
        respuesta_todas = self.client.get(self.URL)

        self.assertEqual(respuesta_reposicion.status_code, status.HTTP_200_OK)
        self.assertNotIn('Alcohol gel', nombres(respuesta_reposicion))
        self.assertNotIn('Alcohol gel', nombres(respuesta_todas))

    def test_recurso_sin_stock_minimo_no_genera_reposicion(self):
        """El mesón tiene 0 disponibles, pero sin stock mínimo no se repone: no hay alerta."""
        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertNotIn('Mesón', nombres(respuesta))

    def test_unidad_danada_y_en_mantencion_generan_su_alerta(self):
        """La unidad dañada da una alerta de reparación y la que está en mantención, una de mantención."""
        respuesta_reparacion = self.client.get(self.URL, {'tipo': 'reparacion'})
        respuesta_mantencion = self.client.get(self.URL, {'tipo': 'mantencion'})

        self.assertEqual(respuesta_reparacion.status_code, status.HTTP_200_OK)
        self.assertEqual(nombres(respuesta_reparacion), ['Multímetro'])
        self.assertEqual(respuesta_reparacion.data['results'][0]['cantidad_afectada'], 1)

        self.assertEqual(respuesta_mantencion.status_code, status.HTTP_200_OK)
        self.assertEqual(nombres(respuesta_mantencion), ['Multímetro'])
        self.assertEqual(respuesta_mantencion.data['results'][0]['cantidad_afectada'], 1)

    def test_sin_filtro_cuenta_todas_las_alertas(self):
        """Sin ?tipo= salen las 3 alertas, una por recurso y tipo, sin repetir (CA-05.1, CA-09.4).

        "count" es el número que muestra el contador de alertas del menú.
        """
        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['count'], 3)

    def test_alerta_de_reposicion_desaparece_al_reponer(self):
        """Si los guantes vuelven a tener 10 disponibles, la alerta de reposición desaparece sola (CA-05.3)."""
        # save() guarda el cambio en la base: la vista vuelve a leer los recursos
        # desde la base, así que cambiar solo el objeto en memoria no serviría.
        self.guantes.cantidad_disponible = 10
        self.guantes.save()

        respuesta = self.client.get(self.URL, {'tipo': 'reposicion'})

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['count'], 0)

    def test_tipo_inexistente_400(self):
        """Un tipo mal escrito responde 400 con el error en "tipo", no una lista vacía."""
        respuesta = self.client.get(self.URL, {'tipo': 'reposision'})

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('tipo', respuesta.data)


class PermisosAlertasTests(APITestCase):
    """GET /api/alertas/ por rol (EsEncargadoODepartamento, usuarios/permisos.py).

    No hace falta inventario: aquí solo importa el código de respuesta.
    """

    URL = '/api/alertas/'

    @classmethod
    def setUpTestData(cls):
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        cls.departamento = crear_usuario('departamento@prueba.cl', Perfil.DEPARTAMENTO)

    def test_departamento_ve_las_alertas_200(self):
        """El departamento puede ver el panel de alertas (RF-04)."""
        self.client.force_authenticate(self.departamento)

        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        # Respuesta paginada: trae el total y la lista de la página.
        self.assertIn('count', respuesta.data)
        self.assertIn('results', respuesta.data)

    def test_docente_no_ve_las_alertas_403(self):
        """El docente no ve el panel de alertas (CA-05.4)."""
        self.client.force_authenticate(self.docente)

        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    def test_sin_sesion_403(self):
        """Sin sesión ni token responde 403 (la primera autenticación de settings.py es la de sesión)."""
        respuesta = self.client.get(self.URL)

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
