"""Capa de aplicación: casos de uso del departamento de ventas."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from app.dominio import Pedido, Producto, ReglaDeNegocioError
from app.persistencia import Repositorio

Reloj = Callable[[], datetime]


class ServicioVentas:
    def __init__(self, repositorio: Repositorio, reloj: Reloj = datetime.now):
        self.repositorio = repositorio
        self.reloj = reloj

    def menu(self) -> list[Producto]:
        """RF-01: menú, platos y precios vigentes."""
        return self.repositorio.listar_productos()

    def registrar_pedido(self, mesa: int, camarero_dni: str,
                         lineas: list[tuple[str, int]]) -> Pedido:
        """RF-02: registra el pedido de una mesa y calcula el presupuesto inicial."""
        if not lineas:
            raise ReglaDeNegocioError("El pedido debe tener al menos un producto.")
        ahora = self.reloj()
        pedido = Pedido(mesa=mesa, camarero_dni=camarero_dni, fecha_hora=ahora)
        for codigo, cantidad in lineas:
            producto = self.repositorio.obtener_producto(codigo)
            if producto is None:
                raise ReglaDeNegocioError(f"El producto {codigo} no existe en el menú.")
            pedido.agregar_detalle(producto, cantidad, ahora)
        return self.repositorio.guardar_pedido(pedido)

    def obtener_pedido(self, pedido_id: int) -> Pedido:
        pedido = self.repositorio.obtener_pedido(pedido_id)
        if pedido is None:
            raise ReglaDeNegocioError(f"El pedido {pedido_id} no existe.")
        return pedido
