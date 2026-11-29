"""
Carga masiva de recursos desde la planilla Excel (HU-16, EVA3 J4).

El front lee y revisa la planilla, crea las categorías y salas que falten y
después manda los recursos por tandas a POST /api/recursos/importar/.
Aquí se validan y se guardan.

Regla principal: o se guarda la tanda ENTERA o no se guarda nada.
Por eso primero se revisan todas las filas (sin tocar la base) y, solo si
ninguna tiene errores, se guardan todas dentro de transaction.atomic().

¿Por qué no un POST /api/recursos/ por fila? Así son ~16 peticiones en vez
de más de 250 (recursos + unidades) contra un servidor gratuito lento, y una
tanda nunca queda guardada a medias (plan-eva3.md, sección 4).
"""
from django.db import transaction

from .models import Unidad
from .serializers import RecursoSerializer

# Máximo de recursos por petición. El front manda de a 9 (RECURSOS_POR_TANDA);
# el límite evita que una sola petición enorme deje colgado al servidor gratuito.
MAXIMO_POR_TANDA = 50

# Mismo largo máximo que Unidad.numero en models.py.
LARGO_MAXIMO_NUMERO = 60


def revisar_unidades(unidades):
    """Revisa la lista de n° de serie de un recurso. Devuelve (numeros_limpios, error).

    Si no hay error, error es ''. Los números se comparan sin importar
    mayúsculas: "abc-1" y "ABC-1" cuentan como repetidos (CA-12.2).
    """
    if not isinstance(unidades, list):
        return [], 'Debe ser una lista de números de serie, ej: ["FLK-0001", "FLK-0002"].'

    numeros = []
    vistos = []  # los mismos números en minúsculas, para detectar repetidos
    for numero in unidades:
        if not isinstance(numero, str) or numero.strip() == '':
            return [], 'Cada número de serie debe ser un texto no vacío.'
        numero = numero.strip()
        if len(numero) > LARGO_MAXIMO_NUMERO:
            return [], f'El número "{numero}" tiene más de {LARGO_MAXIMO_NUMERO} caracteres.'
        if numero.lower() in vistos:
            return [], f'El número "{numero}" está repetido en este recurso.'
        numeros.append(numero)
        vistos.append(numero.lower())
    return numeros, ''


def revisar_filas(filas):
    """Valida todas las filas SIN guardar nada.

    Devuelve (validas, errores):
    - validas: lista de (serializer ya validado, números de serie) para guardar después.
    - errores: lista de {"fila": n, "errores": {...}}; vacía si todo está bien.
    """
    validas = []
    errores = []

    # enumerate(..., start=1) numera las filas desde 1.
    for indice, fila in enumerate(filas, start=1):
        if not isinstance(fila, dict):
            errores.append({'fila': indice, 'errores': {'fila': 'Cada recurso debe ser un objeto JSON.'}})
            continue

        # Si el front manda "fila" (el n° de fila del Excel), el error se informa con
        # ese número, así el encargado la encuentra en la planilla. Si no, el orden en la lista.
        numero_fila = fila.get('fila', indice)

        # Se reutiliza el mismo serializer de POST /api/recursos/: mismas reglas
        # (fecha no futura, categoría y sala existentes...) y mismos mensajes.
        # Los campos que no conoce ("fila", "unidades") los ignora.
        serializer = RecursoSerializer(data=fila)
        errores_fila = {}
        if not serializer.is_valid():
            errores_fila = dict(serializer.errors)

        numeros, error_unidades = revisar_unidades(fila.get('unidades', []))
        if error_unidades != '':
            errores_fila['unidades'] = [error_unidades]

        if errores_fila:
            errores.append({'fila': numero_fila, 'errores': errores_fila})
        else:
            validas.append((serializer, numeros))

    return validas, errores


def importar_recursos(filas):
    """Crea los recursos de una tanda con sus unidades. Devuelve (resultado, errores).

    - Si hay errores, no se guarda nada y resultado es None.
    - Si no, resultado = {"recursos_creados": n, "unidades_creadas": m, "ids": [...]}.
      "ids" son los id de los recursos nuevos, en el mismo orden de las filas: el front
      los usa para pedir cada recurso recién creado (GET /api/recursos/{id}/).
    """
    if not isinstance(filas, list) or len(filas) == 0:
        return None, [{'fila': None, 'errores': {'recursos': 'Envía una lista con al menos un recurso.'}}]
    if len(filas) > MAXIMO_POR_TANDA:
        return None, [{'fila': None, 'errores': {
            'recursos': f'Máximo {MAXIMO_POR_TANDA} recursos por petición; envíalos por tandas.'}}]

    validas, errores = revisar_filas(filas)
    if errores:
        return None, errores

    # transaction.atomic(): si algo falla a la mitad (por ejemplo, se cae la conexión),
    # PostgreSQL deshace todo lo de este bloque y la tanda no queda guardada a medias.
    unidades_creadas = 0
    ids = []
    with transaction.atomic():
        for serializer, numeros in validas:
            recurso = serializer.save()
            ids.append(recurso.id)
            for numero in numeros:
                # Las unidades importadas entran disponibles (estado por defecto del modelo).
                Unidad.objects.create(recurso=recurso, numero=numero)
                unidades_creadas = unidades_creadas + 1

    return {'recursos_creados': len(validas), 'unidades_creadas': unidades_creadas, 'ids': ids}, []
