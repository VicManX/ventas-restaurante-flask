"""Pruebas de la falla de integración con la impresora (RF-04).

Trazabilidad: CP-08 de PA01. Objetivo: una falla de impresión deja el comprobante en
FallaImpresion sin duplicarlo; el reintento exitoso lo pasa a Impreso sin recalcular.
Principio: el adaptador de impresión es un doble que falla a voluntad de la prueba.
Procedimiento: emitir con la impresora en falla, verificar estado y unicidad, reintentar.
"""
from decimal import Decimal

from app.facturacion import ImpresoraSimulada, ServicioFacturacion
from app.servicios import ServicioVentas
from tests.conftest import reloj_fijo


def _pedido(repositorio):
    return ServicioVentas(repositorio, reloj_fijo).registrar_pedido(
        mesa=4, camarero_dni="12345678", lineas=[("P01", 1), ("B01", 2)])


def test_cp08_falla_de_impresion_deja_el_comprobante_en_falla_sin_duplicar(repositorio):
    pedido = _pedido(repositorio)
    impresora = ImpresoraSimulada(falla=True)
    servicio = ServicioFacturacion(repositorio, impresora, reloj_fijo)

    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Boleta")

    assert comprobante.estado == "FallaImpresion"
    assert impresora.impresos == []
    assert len(repositorio.listar_comprobantes()) == 1
    assert repositorio.obtener_pedido(pedido.id).estado == "Facturado"


def test_cp08_reintento_exitoso_imprime_sin_recalcular_ni_duplicar(repositorio):
    pedido = _pedido(repositorio)
    impresora = ImpresoraSimulada(falla=True)
    servicio = ServicioFacturacion(repositorio, impresora, reloj_fijo)
    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Boleta")

    impresora.falla = False
    reimpreso = servicio.reintentar_impresion(comprobante.id)

    assert reimpreso.id == comprobante.id
    assert reimpreso.estado == "Impreso"
    assert reimpreso.total == Decimal("44.00")
    assert impresora.impresos == [comprobante.id]
    assert len(repositorio.listar_comprobantes()) == 1


def test_cp08_reintento_fallido_mantiene_la_falla(repositorio):
    pedido = _pedido(repositorio)
    impresora = ImpresoraSimulada(falla=True)
    servicio = ServicioFacturacion(repositorio, impresora, reloj_fijo)
    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Boleta")

    reimpreso = servicio.reintentar_impresion(comprobante.id)

    assert reimpreso.estado == "FallaImpresion"
    assert len(repositorio.listar_comprobantes()) == 1


def test_reintento_de_un_comprobante_impreso_no_vuelve_a_imprimir(repositorio):
    pedido = _pedido(repositorio)
    impresora = ImpresoraSimulada()
    servicio = ServicioFacturacion(repositorio, impresora, reloj_fijo)
    comprobante = servicio.emitir_comprobante(pedido.id, tipo="Boleta")

    servicio.reintentar_impresion(comprobante.id)

    assert impresora.impresos == [comprobante.id]


def test_reintentar_impresion_desde_la_tableta(app, cliente):
    app.config["IMPRESORA"] = ImpresoraSimulada(falla=True)
    cliente.post("/pedidos", data={"mesa": "4", "camarero_dni": "12345678", "cantidad_P01": "1"})
    respuesta = cliente.post("/pedidos/1/comprobante", data={"tipo": "Boleta"},
                             follow_redirects=True)
    assert "FallaImpresion" in respuesta.get_data(as_text=True)

    app.config["IMPRESORA"].falla = False
    respuesta = cliente.post("/comprobantes/1/reimprimir", follow_redirects=True)
    assert "Impreso" in respuesta.get_data(as_text=True)


def test_la_impresora_en_falla_se_configura_por_variable_de_entorno(monkeypatch):
    """Permite demostrar CP-08 desde la aplicación en ejecución (IMPRESORA_FALLA=1)."""
    from app import create_app
    monkeypatch.setenv("IMPRESORA_FALLA", "1")
    aplicacion = create_app("sqlite://")
    assert aplicacion.config["IMPRESORA"].falla is True
    monkeypatch.delenv("IMPRESORA_FALLA")
    assert create_app("sqlite://").config["IMPRESORA"].falla is False
