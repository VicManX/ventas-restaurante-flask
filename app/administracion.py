"""Administración de mesas y camareros (RF-05): puerto del subsistema de RR. HH. y
servicio de aplicación del terminal de gerencia."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.dominio import ReglaDeNegocioError
from app.persistencia import Repositorio


@dataclass(frozen=True)
class Mesa:
    numero: int


@dataclass
class AsignacionMesa:
    mesa: int
    camarero_dni: str
    camarero_nombre: str  # copiado de RR. HH. al asignar (datos verificados)
    inicio: datetime
    fin: datetime
    id: int | None = None


class DirectorioPersonalSimulado:
    """Doble del subsistema de RR. HH.: DNI → (nombres, apellidos). Datos ficticios."""

    def __init__(self, personal: dict[str, tuple[str, str]] | None = None):
        self.personal = personal if personal is not None else {
            "12345678": ("Ana", "Quispe Rojas"),
            "87654321": ("Luis", "Mamani Flores"),
            "45678912": ("Rosa", "Huamán Paredes"),
        }

    def buscar(self, dni: str) -> tuple[str, str] | None:
        return self.personal.get(dni)


class ServicioAdministracion:
    def __init__(self, repositorio: Repositorio, directorio: DirectorioPersonalSimulado):
        self.repositorio = repositorio
        self.directorio = directorio

    def configurar_mesas(self, numero_mesas: int) -> list[Mesa]:
        """RF-05: mesas numeradas de 1 a n (configuración semanal del gerente)."""
        if numero_mesas <= 0:
            raise ReglaDeNegocioError("El número de mesas debe ser mayor que cero.")
        mesas = [Mesa(n) for n in range(1, numero_mesas + 1)]
        self.repositorio.guardar_mesas(mesas)
        return mesas

    def asignar_mesa(self, mesa: int, camarero_dni: str,
                     inicio: datetime, fin: datetime) -> AsignacionMesa:
        """CP-06: la asignación conserva el periodo y usa datos verificados de RR. HH."""
        if inicio >= fin:
            raise ReglaDeNegocioError("El inicio del periodo debe ser anterior al fin.")
        if mesa not in [m.numero for m in self.repositorio.listar_mesas()]:
            raise ReglaDeNegocioError(f"La mesa {mesa} no está configurada.")
        persona = self.directorio.buscar(camarero_dni)
        if persona is None:
            raise ReglaDeNegocioError(f"El DNI {camarero_dni} no figura en RR. HH.")
        asignacion = AsignacionMesa(mesa=mesa, camarero_dni=camarero_dni,
                                    camarero_nombre=f"{persona[0]} {persona[1]}",
                                    inicio=inicio, fin=fin)
        return self.repositorio.guardar_asignacion(asignacion)
