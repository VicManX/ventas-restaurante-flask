"""Pruebas de facturación (RF-04): emisión de comprobantes.

Trazabilidad: CP-05 de PA01 (emitir comprobante). Objetivo: al pedir la cuenta se genera un
único comprobante, el pedido pasa a Facturado y se solicita la impresión mediante el adaptador.
Principio: el adaptador de impresión es un doble controlado por la prueba.
Procedimiento: registrar un pedido, emitir el comprobante, verificar estados, total y doble.
"""
from decimal import Decimal

import pytest

from app.dominio import ReglaDeNegocioError
from app.facturacion import ImpresoraSimulada, ServicioFacturacion
from app.servicios import ServicioVentas
from tests.conftest import HORA_FIJA, reloj_fijo


@pytest.fixture
def pedido(repositorio):
    return ServicioVentas(repositorio, reloj_fijo).registrar_pedido(
        mesa=4, camarero_dni="12345678", lineas=[("P01", 1), ("B01", 2)])


def test_cp05_emitir_comprobante_factura_el_pedido_y_solicita_impresion(repositorio, pedido):
    impresora = ImpresoraSimulada()
    servicio = ServicioFacturacion(repositorio, impresora, reloj_fijo)

    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Boleta")

    assert comprobante.id is not None
    assert comprobante.tipo == "Boleta"
    assert comprobante.total == Decimal("44.00")
    assert comprobante.fecha_hora == HORA_FIJA
    assert comprobante.estado == "Impreso"
    assert repositorio.obtener_pedido(pedido.id).estado == "Facturado"
    assert impresora.impresos == [comprobante.id]


def test_cp05_el_total_se_conserva_en_el_comprobante(repositorio, pedido):
    servicio = ServicioFacturacion(repositorio, ImpresoraSimulada(), reloj_fijo)
    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Factura")
    leido = repositorio.obtener_comprobante(comprobante.id)
    assert leido.total == Decimal("44.00") and leido.pedido_id == pedido.id


def test_un_pedido_facturado_no_admite_otro_comprobante(repositorio, pedido):
    servicio = ServicioFacturacion(repositorio, ImpresoraSimulada(), reloj_fijo)
    servicio.emitir_comprobante(pedido.id, tipo="Boleta")
    with pytest.raises(ReglaDeNegocioError):
        servicio.emitir_comprobante(pedido.id, tipo="Boleta")
    assert len(repositorio.listar_comprobantes()) == 1


def test_tipo_de_comprobante_invalido_es_rechazado(repositorio, pedido):
    servicio = ServicioFacturacion(repositorio, ImpresoraSimulada(), reloj_fijo)
    with pytest.raises(ReglaDeNegocioError):
        servicio.emitir_comprobante(pedido.id, tipo="Ticket")


def test_emitir_comprobante_desde_la_tableta(cliente):
    cliente.post("/pedidos", data={"mesa": "4", "camarero_dni": "12345678",
                                   "cantidad_P01": "1", "cantidad_B01": "2"})
    respuesta = cliente.post("/pedidos/1/comprobante", data={"tipo": "Boleta"},
                             follow_redirects=True)
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "Boleta" in html and "44.00" in html and "Impreso" in html
