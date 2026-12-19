"""Pruebas unitarias del dominio de ventas (sin Flask ni base de datos).

Trazabilidad: RF-01 y RF-02 de PA01; casos de prueba CP-01 y CP-02 de PA01.
Objetivo: comprobar que el pedido conserva hora, detalle, precio aplicado e importe inicial.
Principio: el dominio es puro; se prueba con valores fijos y sin dependencias.
Procedimiento: construir el pedido, agregar detalles, verificar los valores conservados.
"""
from datetime import datetime
from decimal import Decimal

import pytest

from app.dominio import Pedido, Producto, ReglaDeNegocioError

HORA = datetime(2026, 12, 19, 12, 30, 0)
LOMO = Producto("P01", "Lomo saltado", Decimal("32.00"), requiere_preparacion=True)
CHICHA = Producto("B01", "Chicha morada", Decimal("6.00"), requiere_preparacion=False)


def test_cp01_producto_conserva_nombre_y_precio_vigente():
    """CP-01: el menú muestra productos y precios vigentes."""
    assert LOMO.nombre == "Lomo saltado"
    assert LOMO.precio == Decimal("32.00")


def test_cp02_pedido_conserva_hora_detalle_precio_e_importe_inicial():
    """CP-02: el pedido conserva hora, detalle, precio aplicado e importe inicial."""
    pedido = Pedido(mesa=5, camarero_dni="12345678", fecha_hora=HORA)
    pedido.agregar_detalle(LOMO, cantidad=2, hora_peticion=HORA)
    pedido.agregar_detalle(CHICHA, cantidad=3, hora_peticion=HORA)

    assert pedido.estado == "Abierto"
    assert len(pedido.detalles) == 2
    assert pedido.detalles[0].precio_unitario == Decimal("32.00")
    assert pedido.detalles[0].hora_peticion == HORA
    assert pedido.importe_inicial() == Decimal("82.00")


def test_cp02_precio_aplicado_no_cambia_si_cambia_el_menu():
    """El detalle copia el precio del momento (anticipación al cambio de precios, PA01)."""
    pedido = Pedido(mesa=1, camarero_dni="12345678", fecha_hora=HORA)
    pedido.agregar_detalle(LOMO, cantidad=1, hora_peticion=HORA)
    lomo_mas_caro = Producto("P01", "Lomo saltado", Decimal("35.00"), True)

    assert lomo_mas_caro.precio != pedido.detalles[0].precio_unitario
    assert pedido.importe_inicial() == Decimal("32.00")


def test_cp03_detalle_sin_preparacion_queda_disponible_en_almacen():
    """CP-03: un producto sin preparación no crea solicitud de cocina."""
    pedido = Pedido(mesa=1, camarero_dni="12345678", fecha_hora=HORA)
    pedido.agregar_detalle(CHICHA, cantidad=1, hora_peticion=HORA)
    pedido.agregar_detalle(LOMO, cantidad=1, hora_peticion=HORA)

    assert pedido.detalles[0].estado == "DisponibleAlmacen"
    assert pedido.detalles[1].estado == "EnCola"


@pytest.mark.parametrize("cantidad", [0, -1])
def test_cantidad_invalida_es_rechazada(cantidad):
    pedido = Pedido(mesa=1, camarero_dni="12345678", fecha_hora=HORA)
    with pytest.raises(ReglaDeNegocioError):
        pedido.agregar_detalle(LOMO, cantidad=cantidad, hora_peticion=HORA)


def test_pedido_sin_detalles_no_tiene_importe():
    pedido = Pedido(mesa=1, camarero_dni="12345678", fecha_hora=HORA)
    assert pedido.importe_inicial() == Decimal("0.00")
