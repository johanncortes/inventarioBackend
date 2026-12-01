"""
Tests de la app inventario (EVA3).

Cada test corre en una base de prueba vacía (test_sgil_db) que Django crea y
borra solo; por eso los datos se crean aquí y no se usan los fixtures.
Cómo correrlos:
    python manage.py test inventario                          # todos los de esta app
    python manage.py test inventario.tests.ImportarRecursosTests   # solo una clase

- ImportarRecursosTests: POST /api/recursos/importar/ (J4, HU-16).
- CrearRecursoTests: solo el encargado crea recursos (J5, RNF-05).
- BusquedaSinTildesTests: ?search= no distingue tildes ni mayúsculas (J5, CA-01.2).
- MovimientoTests: un movimiento cambia las cantidades del recurso (J5, HU-02, HU-14).
- CambioUbicacionTests: al cambiar la ubicación queda en el historial con su motivo (HU-11).
- AjusteInventarioTests: el encargado corrige las cantidades a lo que contó (EVA3, HU-06).
"""
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from usuarios.models import Perfil

from .models import Categoria, Movimiento, Recurso, Sala, Torre, Unidad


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
        self.assertEqual(respuesta.data['recursos_creados'], 2)
        self.assertEqual(respuesta.data['unidades_creadas'], 2)
        # Los ids vienen en el orden de las filas: el primero es la balanza.
        balanza_id = Recurso.objects.get(nombre='Balanza digital').id
        pesas_id = Recurso.objects.get(nombre='Juego de pesas').id
        self.assertEqual(respuesta.data['ids'], [balanza_id, pesas_id])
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

    def test_acepta_nombres_largos_de_la_planilla(self):
        """Un kit con todo su contenido en el nombre (338 caracteres, como en la planilla real) se guarda."""
        self.client.force_authenticate(self.encargado)
        tanda = self.tanda_valida()
        tanda['recursos'][1]['nombre'] = 'Kit de espectrómetro ' + 'x' * 317

        respuesta = self.client.post(self.URL, tanda, format='json')

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(Recurso.objects.get(id=respuesta.data['ids'][1]).nombre), 338)

    def test_sin_lista_de_recursos_da_400(self):
        """Un cuerpo sin "recursos" (o con la lista vacía) responde 400."""
        self.client.force_authenticate(self.encargado)

        self.assertEqual(self.client.post(self.URL, {}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(self.URL, {'recursos': []}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)


class CrearRecursoTests(APITestCase):
    """POST /api/recursos/: todos leen, solo el encargado crea (EsEncargadoOSoloLectura)."""

    URL = '/api/recursos/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        cls.categoria = Categoria.objects.create(nombre='Instrumento', descripcion='Instrumentos de medición')
        torre = Torre.objects.create(letra='B')
        cls.sala = Sala.objects.create(torre=torre, numero='307')

    def recurso_nuevo(self):
        return {'nombre': 'Osciloscopio', 'categoria': self.categoria.id, 'sala': self.sala.id,
                'bodega': 'Bodega 1', 'mueble': 'Mueble 2'}

    def test_encargado_crea_recurso_201(self):
        """Se crea el recurso y save() arma solo el código de ubicación."""
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.post(self.URL, self.recurso_nuevo())

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(respuesta.data['codigo_ubicacion'], 'B307-B1-M2')
        self.assertEqual(Recurso.objects.count(), 1)

    def test_docente_no_crea_recurso_403(self):
        """El docente puede ver el inventario, pero no crear: 403 y no se guarda nada."""
        self.client.force_authenticate(self.docente)

        respuesta = self.client.post(self.URL, self.recurso_nuevo())

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Recurso.objects.count(), 0)
        # Leer sí puede.
        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_200_OK)


class BusquedaSinTildesTests(APITestCase):
    """GET /api/recursos/?search=: encuentra el recurso con o sin tildes y mayúsculas.

    Lo hacen juntos el lookup __unaccent (PostgreSQL) y BuscadorSinTildes (sgil/busqueda.py).
    """

    URL = '/api/recursos/'

    @classmethod
    def setUpTestData(cls):
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        categoria = Categoria.objects.create(nombre='Instrumento', descripcion='Instrumentos de medición',
                                             usa_numero_serie=True)
        sala = Sala.objects.create(torre=Torre.objects.create(letra='B'), numero='307')
        multimetro = Recurso.objects.create(nombre='Multímetro Fluke 87V', categoria=categoria, sala=sala,
                                            bodega='Bodega 1', mueble='Mueble 2')
        Unidad.objects.create(recurso=multimetro, numero='FLK-0001')
        Recurso.objects.create(nombre='Balanza analítica', categoria=categoria, sala=sala,
                               bodega='Sala', mueble='Sin mueble')

    def buscar(self, texto):
        """Devuelve los nombres de los recursos que encuentra ?search=texto."""
        self.client.force_authenticate(self.docente)
        respuesta = self.client.get(self.URL, {'search': texto})
        nombres = []
        for recurso in respuesta.data['results']:
            nombres.append(recurso['nombre'])
        return nombres

    def test_sin_tilde_encuentra_el_nombre_con_tilde(self):
        self.assertEqual(self.buscar('multimetro'), ['Multímetro Fluke 87V'])
        self.assertEqual(self.buscar('analitica'), ['Balanza analítica'])

    def test_con_tilde_y_mayusculas_tambien_encuentra(self):
        self.assertEqual(self.buscar('MULTÍMETRO'), ['Multímetro Fluke 87V'])

    def test_busca_por_numero_de_serie_de_una_unidad(self):
        self.assertEqual(self.buscar('flk-0001'), ['Multímetro Fluke 87V'])

    def test_texto_que_no_existe_no_encuentra_nada(self):
        self.assertEqual(self.buscar('microscopio'), [])


class MovimientoTests(APITestCase):
    """POST /api/movimientos/: al registrar un movimiento cambian las cantidades del recurso.

    Las reglas están en inventario/movimientos.py. Las cantidades del recurso se leen
    con GET /api/recursos/{id}/ (campo "cantidades"), igual que lo hace el front.
    """

    URL = '/api/movimientos/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        sala = Sala.objects.create(torre=Torre.objects.create(letra='B'), numero='307')
        # Insumo: se maneja por cantidades (sin n° de serie).
        insumos = Categoria.objects.create(nombre='Insumo', descripcion='Material que se gasta',
                                           usa_stock_minimo=True)
        cls.guantes = Recurso.objects.create(nombre='Guantes de nitrilo', categoria=insumos, sala=sala,
                                             bodega='Bodega 1', mueble='Mueble 1', cantidad_disponible=10)
        # Instrumento: se maneja por unidades con n° de serie.
        instrumentos = Categoria.objects.create(nombre='Instrumento', descripcion='Instrumentos de medición',
                                                usa_numero_serie=True)
        cls.multimetro = Recurso.objects.create(nombre='Multímetro', categoria=instrumentos, sala=sala,
                                                bodega='Bodega 1', mueble='Mueble 2')
        cls.unidad = Unidad.objects.create(recurso=cls.multimetro, numero='FLK-0001')

    def setUp(self):
        self.client.force_authenticate(self.encargado)

    def cantidades(self, recurso):
        """Cantidades por estado del recurso, leídas desde la API."""
        return self.client.get(f'/api/recursos/{recurso.id}/').data['cantidades']

    def test_cambio_de_estado_pasa_cantidad_de_disponible_a_danado(self):
        """3 guantes pasan de Disponible a Dañado: quedan 7 disponibles y 3 dañados (el total no cambia)."""
        respuesta = self.client.post(self.URL, {
            'tipo': 'cambio_estado', 'recurso': self.guantes.id, 'estado_anterior': 'disponible',
            'estado_nuevo': 'danado', 'cantidad': 3, 'motivo': 'Se rompieron al usarlos',
        })

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        cantidades = self.cantidades(self.guantes)
        self.assertEqual(cantidades['disponible'], 7)
        self.assertEqual(cantidades['danado'], 3)
        # Quedó en el historial, a nombre del encargado (perform_create).
        movimiento = Movimiento.objects.get()
        self.assertEqual(movimiento.usuario, self.encargado)

    def test_entrada_suma_a_disponible(self):
        respuesta = self.client.post(self.URL, {
            'tipo': 'entrada', 'recurso': self.guantes.id, 'subtipo': 'reposicion',
            'cantidad': 5, 'fecha_movimiento': '2026-01-15',
        })

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.cantidades(self.guantes)['disponible'], 15)

    def test_cambio_de_estado_de_una_unidad_con_numero_de_serie(self):
        """La unidad FLK-0001 pasa a Dañado: el multímetro queda con 0 disponibles y 1 dañado."""
        respuesta = self.client.post(self.URL, {
            'tipo': 'cambio_estado', 'recurso': self.multimetro.id, 'unidad': self.unidad.id,
            'estado_nuevo': 'danado', 'motivo': 'Punta rota',
        })

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        cantidades = self.cantidades(self.multimetro)
        self.assertEqual(cantidades['disponible'], 0)
        self.assertEqual(cantidades['danado'], 1)

    def test_no_se_mueven_mas_unidades_de_las_que_hay_400(self):
        """Pasar 20 guantes cuando hay 10 responde 400 y las cantidades no cambian."""
        respuesta = self.client.post(self.URL, {
            'tipo': 'cambio_estado', 'recurso': self.guantes.id, 'estado_anterior': 'disponible',
            'estado_nuevo': 'danado', 'cantidad': 20, 'motivo': 'Prueba',
        })

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.cantidades(self.guantes)['disponible'], 10)
        self.assertEqual(Movimiento.objects.count(), 0)


class AjusteInventarioTests(APITestCase):
    """POST /api/movimientos/ con tipo "ajuste": fija las 5 cantidades y queda en el historial.

    Lo usa el encargado al revisar el inventario real (botón "Editar" del front, EVA3).
    """

    URL = '/api/movimientos/'

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        cls.docente = crear_usuario('docente@prueba.cl', Perfil.DOCENTE)
        sala = Sala.objects.create(torre=Torre.objects.create(letra='B'), numero='307')
        insumos = Categoria.objects.create(nombre='Insumo', descripcion='Material que se gasta')
        cls.guantes = Recurso.objects.create(nombre='Guantes de nitrilo', categoria=insumos, sala=sala,
                                             bodega='Bodega 1', mueble='Mueble 1', cantidad_disponible=10)
        instrumentos = Categoria.objects.create(nombre='Instrumento', descripcion='Instrumentos de medición',
                                                usa_numero_serie=True)
        cls.multimetro = Recurso.objects.create(nombre='Multímetro', categoria=instrumentos, sala=sala,
                                                bodega='Bodega 1', mueble='Mueble 2')
        Unidad.objects.create(recurso=cls.multimetro, numero='FLK-0001')

    def setUp(self):
        self.client.force_authenticate(self.encargado)

    def ajuste(self, recurso, disponible, danado, motivo='Conteo de diciembre'):
        """Cuerpo de un ajuste: las cantidades que no se indican quedan en 0."""
        return {
            'tipo': 'ajuste', 'recurso': recurso.id, 'motivo': motivo,
            'cantidad_disponible': disponible, 'cantidad_en_uso': 0, 'cantidad_danado': danado,
            'cantidad_en_mantencion': 0, 'cantidad_dado_de_baja': 0,
        }

    def test_ajuste_fija_las_cantidades_y_queda_en_el_historial(self):
        """Había 10 disponibles; se contaron 8 buenos y 1 dañado."""
        respuesta = self.client.post(self.URL, self.ajuste(self.guantes, 8, 1))

        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        cantidades = self.client.get(f'/api/recursos/{self.guantes.id}/').data['cantidades']
        self.assertEqual(cantidades['disponible'], 8)
        self.assertEqual(cantidades['danado'], 1)
        movimiento = Movimiento.objects.get()
        self.assertEqual(movimiento.tipo, 'ajuste')
        self.assertEqual(movimiento.usuario, self.encargado)
        self.assertEqual(movimiento.cantidad, 9)  # el total nuevo
        self.assertEqual(movimiento.valor_anterior, '10 disp. · 0 en uso · 0 dañ. · 0 mant. · 0 baja')
        self.assertEqual(movimiento.valor_nuevo, '8 disp. · 0 en uso · 1 dañ. · 0 mant. · 0 baja')
        self.assertEqual(respuesta.data['tipo_texto'], 'Ajuste de inventario')

    def test_sin_motivo_da_400_y_no_cambia_nada(self):
        respuesta = self.client.post(self.URL, self.ajuste(self.guantes, 8, 1, motivo=''))

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.guantes.refresh_from_db()
        self.assertEqual(self.guantes.cantidad_disponible, 10)
        self.assertEqual(Movimiento.objects.count(), 0)

    def test_si_falta_una_cantidad_da_400(self):
        cuerpo = self.ajuste(self.guantes, 8, 1)
        del cuerpo['cantidad_en_uso']

        respuesta = self.client.post(self.URL, cuerpo)

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cantidades_iguales_a_las_actuales_da_400(self):
        respuesta = self.client.post(self.URL, self.ajuste(self.guantes, 10, 0))

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Movimiento.objects.count(), 0)

    def test_recurso_con_numero_de_serie_no_se_ajusta_400(self):
        """En los instrumentos se cambia el estado de cada unidad, no las cantidades."""
        respuesta = self.client.post(self.URL, self.ajuste(self.multimetro, 3, 0))

        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_docente_no_puede_ajustar_403(self):
        self.client.force_authenticate(self.docente)

        respuesta = self.client.post(self.URL, self.ajuste(self.guantes, 8, 1))

        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)


class CambioUbicacionTests(APITestCase):
    """PATCH /api/recursos/{id}/ con otra sala: queda un "cambio_ubicacion" en el historial (CA-11.3)."""

    @classmethod
    def setUpTestData(cls):
        cls.encargado = crear_usuario('encargado@prueba.cl', Perfil.ENCARGADO)
        torre = Torre.objects.create(letra='B')
        cls.sala_vieja = Sala.objects.create(torre=torre, numero='307')
        cls.sala_nueva = Sala.objects.create(torre=torre, numero='308')
        categoria = Categoria.objects.create(nombre='Equipo', descripcion='Equipos')
        cls.recurso = Recurso.objects.create(nombre='Osciloscopio', categoria=categoria, sala=cls.sala_vieja,
                                             bodega='Bodega 1', mueble='Mueble 1')

    def test_cambio_de_ubicacion_queda_con_su_motivo(self):
        self.client.force_authenticate(self.encargado)

        respuesta = self.client.patch(f'/api/recursos/{self.recurso.id}/',
                                      {'sala': self.sala_nueva.id, 'motivo': 'Se trasladó al B308'})

        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        movimiento = Movimiento.objects.get(tipo=Movimiento.CAMBIO_UBICACION)
        self.assertEqual(movimiento.valor_anterior, 'B307-B1-M1')
        self.assertEqual(movimiento.valor_nuevo, 'B308-B1-M1')
        self.assertEqual(movimiento.motivo, 'Se trasladó al B308')
        self.assertEqual(movimiento.usuario, self.encargado)

    def test_sin_cambiar_la_sala_no_queda_registro(self):
        self.client.force_authenticate(self.encargado)

        self.client.patch(f'/api/recursos/{self.recurso.id}/', {'nombre': 'Osciloscopio digital'})

        self.assertFalse(Movimiento.objects.filter(tipo=Movimiento.CAMBIO_UBICACION).exists())
