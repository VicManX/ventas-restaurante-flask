"""Facturación (RF-04): comprobantes, puerto de impresión y servicio de aplicación.

Estados del comprobante según la figura 7 de PA01: Generado → Impreso | FallaImpresion;
ninguna transición vuelve a Generado, así que un reintento no recalcula ni duplica.
Supuesto declarado: el total del comprobante es el importe del pedido, sin desglose de
impuestos ni datos del adquirente (la consigna no los define).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.dominio import ReglaDeNegocioError
from app.persistencia import Repositorio

TIPOS = ("Boleta", "Factura")


@dataclass
class Comprobante:
    pedido_id: int
    tipo: str
    total: Decimal
    fecha_hora: datetime
    estado: str = "Generado"  # Generado | Impreso | FallaImpresion
    id: int | None = None


class ErrorDeImpresion(Exception):
    """La impresora inalámbrica no confirmó la impresión."""


class ImpresoraSimulada:
    """Doble del adaptador de impresión: registra los comprobantes impresos y puede fallar."""

    def __init__(self, falla: bool = False):
        self.falla = falla
        self.impresos: list[int] = []

    def imprimir(self, comprobante: Comprobante) -> None:
        if self.falla:
            raise ErrorDeImpresion("La impresora no responde.")
        self.impresos.append(comprobante.id)


class ServicioFacturacion:
    def __init__(self, repositorio: Repositorio, impresora, reloj: Callable[[], datetime]):
        self.repositorio = repositorio
        self.impresora = impresora
        self.reloj = reloj

    def emitir_comprobante(self, pedido_id: int, tipo: str) -> Comprobante:
        """CP-05: genera un comprobante único, factura el pedido y solicita la impresión."""
        if tipo not in TIPOS:
            raise ReglaDeNegocioError(f"Tipo de comprobante no admitido: {tipo}.")
        pedido = self.repositorio.obtener_pedido(pedido_id)
        if pedido is None:
            raise ReglaDeNegocioError(f"El pedido {pedido_id} no existe.")
        if pedido.estado == "Facturado":
            raise ReglaDeNegocioError("El pedido ya tiene un comprobante emitido.")
        if not pedido.detalles:
            raise ReglaDeNegocioError("No se puede facturar un pedido sin productos.")
        comprobante = Comprobante(pedido_id=pedido.id, tipo=tipo,
                                  total=pedido.importe_inicial(), fecha_hora=self.reloj())
        pedido.estado = "Facturado"
        self.repositorio.guardar_pedido(pedido)
        comprobante = self.repositorio.guardar_comprobante(comprobante)
        return self._imprimir(comprobante)

    def reintentar_impresion(self, comprobante_id: int) -> Comprobante:
        """CP-08: un reintento solo cambia el estado; nunca recalcula ni duplica."""
        comprobante = self.repositorio.obtener_comprobante(comprobante_id)
        if comprobante is None:
            raise ReglaDeNegocioError(f"El comprobante {comprobante_id} no existe.")
        if comprobante.estado == "Impreso":
            return comprobante
        return self._imprimir(comprobante)

    def _imprimir(self, comprobante: Comprobante) -> Comprobante:
        try:
            self.impresora.imprimir(comprobante)
            comprobante.estado = "Impreso"
        except ErrorDeImpresion:
            comprobante.estado = "FallaImpresion"
        return self.repositorio.guardar_comprobante(comprobante)
