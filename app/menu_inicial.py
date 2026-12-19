"""Menú de ejemplo cargado cuando la base de datos está vacía (datos ficticios)."""
from decimal import Decimal

from app.dominio import Producto
from app.persistencia import Repositorio

MENU_INICIAL = [
    Producto("P01", "Lomo saltado", Decimal("32.00"), True),
    Producto("P02", "Ají de gallina", Decimal("28.50"), True),
    Producto("P03", "Trucha frita", Decimal("30.00"), True),
    Producto("B01", "Chicha morada", Decimal("6.00"), False),
    Producto("B02", "Agua mineral", Decimal("4.00"), False),
    Producto("D01", "Pan de la casa", Decimal("3.00"), False),
]


def cargar_si_vacio(repositorio: Repositorio) -> None:
    if not repositorio.listar_productos():
        for producto in MENU_INICIAL:
            repositorio.guardar_producto(producto)
