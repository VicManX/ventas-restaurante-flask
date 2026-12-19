"""Pruebas del servicio de ventas con el repositorio real sobre SQLite en memoria."""
from decimal import Decimal

import pytest

from app.dominio import ReglaDeNegocioError
from app.servicios import ServicioVentas
from tests.conftest import HORA_FIJA, reloj_fijo


def test_menu_lista_los_productos_con_precio(repositorio):
    servicio = ServicioVentas(repositorio, reloj_fijo)
    menu = servicio.menu()
    assert [p.codigo for p in menu] == ["B01", "B02", "P01", "P02"]
    assert menu[2].precio == Decimal("32.00")


def test_registrar_pedido_guarda_y_devuelve_el_presupuesto_inicial(repositorio):
    servicio = ServicioVentas(repositorio, reloj_fijo)
    pedido = servicio.registrar_pedido(mesa=4, camarero_dni="12345678",
                                       lineas=[("P01", 1), ("B01", 2)])

    guardado = repositorio.obtener_pedido(pedido.id)
    assert guardado.mesa == 4
    assert guardado.fecha_hora == HORA_FIJA
    assert guardado.importe_inicial() == Decimal("44.00")
    assert [d.estado for d in guardado.detalles] == ["EnCola", "DisponibleAlmacen"]


def test_registrar_pedido_sin_lineas_es_rechazado(repositorio):
    servicio = ServicioVentas(repositorio, reloj_fijo)
    with pytest.raises(ReglaDeNegocioError):
        servicio.registrar_pedido(mesa=4, camarero_dni="12345678", lineas=[])


def test_registrar_pedido_con_producto_inexistente_es_rechazado(repositorio):
    servicio = ServicioVentas(repositorio, reloj_fijo)
    with pytest.raises(ReglaDeNegocioError):
        servicio.registrar_pedido(mesa=4, camarero_dni="12345678", lineas=[("X99", 1)])
