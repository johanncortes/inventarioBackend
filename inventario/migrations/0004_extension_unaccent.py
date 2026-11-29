# Activa la extensión "unaccent" de PostgreSQL (EVA3).
#
# unaccent() es una función de PostgreSQL que quita las tildes: unaccent('Multímetro') = 'Multimetro'.
# Viene con PostgreSQL pero hay que activarla una vez en cada base; esta migración lo hace
# sola al correr "migrate" (en local, en la base de los tests y en Render).
# La usa el buscador del inventario (?search=) con el lookup __unaccent (ver inventario/views.py).
# Con MySQL no hacía falta porque su collation ya comparaba sin tildes.
from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('inventario', '0003_movimiento'),
    ]

    operations = [
        UnaccentExtension(),
    ]
