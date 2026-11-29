"""
Buscador sin tildes para los listados de la API (?search=), EVA3.

Con MySQL la búsqueda no distinguía tildes gracias a la collation de la base.
PostgreSQL sí las distingue, así que se resuelve en dos partes:
  1. En la base: los search_fields de la vista usan "__unaccent"
     (ej: 'nombre__unaccent'), que le quita las tildes a la columna.
  2. En el texto buscado: BuscadorSinTildes se las quita a lo que escribe el usuario.
Así "multimetro", "multímetro" y "MULTÍMETRO" encuentran "Multímetro".
Las mayúsculas no son problema: DRF busca con icontains, que ya las ignora.

Cubre el buscador del inventario (CA-01.2) y los de categorías y usuarios.
"""
import unicodedata

from rest_framework.filters import SearchFilter


def quitar_tildes(texto):
    """Devuelve el texto sin tildes: 'Multímetro' → 'Multimetro', 'Muñoz' → 'Munoz'.

    normalize('NFD') separa cada letra de su tilde ('í' queda como 'i' + '´').
    Las tildes sueltas son de la categoría 'Mn' de Unicode, así que se descartan.
    La ñ también queda como n, igual que hace unaccent() en PostgreSQL.
    """
    letras = []
    for caracter in unicodedata.normalize('NFD', texto):
        if unicodedata.category(caracter) != 'Mn':
            letras.append(caracter)
    return ''.join(letras)


class BuscadorSinTildes(SearchFilter):
    """El SearchFilter de DRF, pero quitándole las tildes al texto buscado.

    Solo cambia get_search_terms(), que es donde DRF lee ?search= y lo separa en palabras.
    Se usa SOLO en vistas cuyos search_fields terminan en "__unaccent": si la columna
    tiene tildes y el texto buscado no, no encontraría nada.
    """

    def get_search_terms(self, request):
        terminos = super().get_search_terms(request)
        return [quitar_tildes(termino) for termino in terminos]
