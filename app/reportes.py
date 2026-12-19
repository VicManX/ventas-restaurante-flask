"""Consultas del gerente (RF-06): resumen de ventas por mesa y periodo."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.persistencia import Repositorio


@dataclass
class ResumenMesa:
    mesa: int
    total_ventas: Decimal = Decimal("0.00")
    comprobantes: int = 0
    camareros: list[str] = field(default_factory=list)


class ServicioReportes:
    def __init__(self, repositorio: Repositorio):
        self.repositorio = repositorio

    def resumen_ventas(self, inicio: datetime, fin: datetime) -> list[ResumenMesa]:
        """CP-07: lista ordenada por mesa; ventas = comprobantes emitidos en el periodo;
        camareros = asignaciones que se superponen con el periodo (decisión de PA01, §3.4)."""
        filas = {m.numero: ResumenMesa(m.numero) for m in self.repositorio.listar_mesas()}
        for mesa, total in self.repositorio.ventas_por_mesa(inicio, fin):
            fila = filas.setdefault(mesa, ResumenMesa(mesa))
            fila.total_ventas = (fila.total_ventas + total).quantize(Decimal("0.01"))
            fila.comprobantes += 1
        for asignacion in self.repositorio.listar_asignaciones():
            if asignacion.inicio <= fin and asignacion.fin >= inicio:
                fila = filas.setdefault(asignacion.mesa, ResumenMesa(asignacion.mesa))
                if asignacion.camarero_nombre not in fila.camareros:
                    fila.camareros.append(asignacion.camarero_nombre)
        return [filas[k] for k in sorted(filas)]
