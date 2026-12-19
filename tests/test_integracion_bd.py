"""Prueba de integración con la base de datos real.

Usa ``DATABASE_URL`` si está definida (PostgreSQL en la integración continua); si no,
SQLite en un archivo temporal. Verifica que el pedido se persiste y se recupera completo.
"""
import os
from datetime import datetime
from decimal import Decimal

from app.dominio import Producto
from app.persistencia import Repositorio, crear_motor
from app.servicios import ServicioVentas


def test_pedido_persistido_se_recupera_con_sus_detalles(tmp_path):
    url = os.environ.get("DATABASE_URL") or f"sqlite:///{tmp_path / 'integracion.sqlite3'}"
    repo = Repositorio(crear_motor(url))
    repo.reiniciar()
    repo.guardar_producto(Producto("P01", "Lomo saltado", Decimal("32.00"), True))
    repo.guardar_producto(Producto("B01", "Chicha morada", Decimal("6.00"), False))
    hora = datetime(2026, 12, 19, 13, 0, 0)
    servicio = ServicioVentas(repo, lambda: hora)

    pedido = servicio.registrar_pedido(mesa=7, camarero_dni="87654321",
                                       lineas=[("P01", 2), ("B01", 1)])

    # Un repositorio nuevo sobre el mismo motor: lo leído viene de la base de datos.
    otro = Repositorio(repo.motor)
    leido = otro.obtener_pedido(pedido.id)
    assert leido.mesa == 7 and leido.camarero_dni == "87654321"
    assert leido.fecha_hora == hora
    assert leido.importe_inicial() == Decimal("70.00")
    assert leido.detalles[0].precio_unitario == Decimal("32.00")
    assert leido.detalles[1].estado == "DisponibleAlmacen"
