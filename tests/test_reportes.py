"""Pruebas del resumen de ventas por mesa y periodo (RF-06).

Trazabilidad: CP-07 de PA01. Objetivo: para el periodo indicado, la lista se ordena por mesa
y cada mesa muestra su resumen de ventas y los camareros asignados.
Principio: los datos se preparan con los servicios reales sobre SQLite en memoria.
Procedimiento: configurar mesas, asignar camareros, facturar pedidos dentro y fuera del
periodo, consultar el resumen y verificar orden, totales y camareros.
"""
from datetime import datetime
from decimal import Decimal

from app.administracion import DirectorioPersonalSimulado, ServicioAdministracion
from app.facturacion import ImpresoraSimulada, ServicioFacturacion
from app.reportes import ServicioReportes
from app.servicios import ServicioVentas

INICIO = datetime(2026, 12, 14, 0, 0)
FIN = datetime(2026, 12, 20, 23, 59)
DENTRO = datetime(2026, 12, 19, 13, 0)
FUERA = datetime(2026, 12, 10, 13, 0)


def _preparar(repositorio):
    admin = ServicioAdministracion(repositorio, DirectorioPersonalSimulado())
    admin.configurar_mesas(3)
    admin.asignar_mesa(1, "12345678", INICIO, FIN)                       # Ana, dentro
    admin.asignar_mesa(2, "87654321", INICIO, FIN)                       # Luis, dentro
    admin.asignar_mesa(2, "45678912", datetime(2026, 12, 1), datetime(2026, 12, 5))  # fuera

    def facturar(mesa, lineas, hora):
        pedido = ServicioVentas(repositorio, lambda: hora).registrar_pedido(mesa, "x", lineas)
        ServicioFacturacion(repositorio, ImpresoraSimulada(), lambda: hora).emitir_comprobante(
            pedido.id, "Boleta")

    facturar(2, [("P01", 1)], DENTRO)              # 32.00 en mesa 2
    facturar(1, [("B01", 2)], DENTRO)              # 12.00 en mesa 1
    facturar(1, [("P02", 1)], DENTRO)              # 28.50 en mesa 1
    facturar(3, [("P01", 3)], FUERA)               # fuera del periodo: no cuenta
    # pedido sin facturar: no cuenta como venta
    ServicioVentas(repositorio, lambda: DENTRO).registrar_pedido(3, "x", [("P01", 1)])


def test_cp07_resumen_ordenado_por_mesa_con_ventas_y_camareros(repositorio):
    _preparar(repositorio)
    resumen = ServicioReportes(repositorio).resumen_ventas(INICIO, FIN)

    assert [fila.mesa for fila in resumen] == [1, 2, 3]
    assert resumen[0].total_ventas == Decimal("40.50") and resumen[0].comprobantes == 2
    assert resumen[0].camareros == ["Ana Quispe Rojas"]
    assert resumen[1].total_ventas == Decimal("32.00") and resumen[1].comprobantes == 1
    assert resumen[1].camareros == ["Luis Mamani Flores"]
    assert resumen[2].total_ventas == Decimal("0.00") and resumen[2].comprobantes == 0
    assert resumen[2].camareros == []


def test_cp07_solo_cuenta_comprobantes_del_periodo(repositorio):
    _preparar(repositorio)
    resumen = ServicioReportes(repositorio).resumen_ventas(datetime(2026, 12, 9),
                                                           datetime(2026, 12, 11))
    assert [(f.mesa, f.total_ventas) for f in resumen] == [
        (1, Decimal("0.00")), (2, Decimal("0.00")), (3, Decimal("96.00"))]


def test_terminal_de_gerencia_muestra_el_resumen(cliente, repositorio):
    _preparar(repositorio)
    respuesta = cliente.get("/reportes/ventas?inicio=2026-12-14T00:00&fin=2026-12-20T23:59")
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "40.50" in html and "Ana Quispe Rojas" in html and "Luis Mamani Flores" in html


def test_periodo_invalido_en_el_reporte_devuelve_error(cliente):
    respuesta = cliente.get("/reportes/ventas?inicio=hoy&fin=manana")
    assert respuesta.status_code == 400
