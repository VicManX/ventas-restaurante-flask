"""Dominio del módulo de ventas: reglas del restaurante sin dependencias de Flask ni de
la base de datos (arquitectura por capas de PA01, modelo de dominio de la figura 4).

Decimal con dos decimales para los importes; los estados siguen las figuras 5 a 7 de PA01.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

CENTIMOS = Decimal("0.01")


class ReglaDeNegocioError(Exception):
    """Violación de una regla del dominio; la capa web la traduce a un mensaje."""


@dataclass(frozen=True)
class Producto:
    codigo: str
    nombre: str
    precio: Decimal
    requiere_preparacion: bool


@dataclass
class DetallePedido:
    producto_codigo: str
    nombre: str
    precio_unitario: Decimal
    cantidad: int
    hora_peticion: datetime
    estado: str  # EnCola | DisponibleAlmacen | Listo | Entregado (figura 5 de PA01)

    def importe(self) -> Decimal:
        return (self.precio_unitario * self.cantidad).quantize(CENTIMOS)


@dataclass
class Pedido:
    mesa: int
    camarero_dni: str
    fecha_hora: datetime
    id: int | None = None
    estado: str = "Abierto"  # Abierto | CuentaSolicitada | Facturado (figura 6 de PA01)
    detalles: list[DetallePedido] = field(default_factory=list)

    def agregar_detalle(self, producto: Producto, cantidad: int, hora_peticion: datetime) -> None:
        """RF-02: registra la petición con el precio aplicado y la hora; clasifica el detalle
        según requiera o no preparación (CP-03)."""
        if self.estado != "Abierto":
            raise ReglaDeNegocioError("Solo se agregan productos a un pedido abierto.")
        if cantidad <= 0:
            raise ReglaDeNegocioError("La cantidad debe ser mayor que cero.")
        estado = "EnCola" if producto.requiere_preparacion else "DisponibleAlmacen"
        self.detalles.append(DetallePedido(
            producto_codigo=producto.codigo, nombre=producto.nombre,
            precio_unitario=producto.precio, cantidad=cantidad,
            hora_peticion=hora_peticion, estado=estado,
        ))

    def importe_inicial(self) -> Decimal:
        """Presupuesto inicial que se indica a los comensales (RF-02)."""
        total = sum((d.importe() for d in self.detalles), Decimal("0"))
        return total.quantize(CENTIMOS)
