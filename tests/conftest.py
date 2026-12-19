"""Dobles y accesorios comunes de las pruebas.

Cada prueba recibe una base de datos SQLite en memoria (rápida y aislada); la prueba de
integración usa ``DATABASE_URL`` cuando está definida (PostgreSQL en la integración continua).
"""
from datetime import datetime
from decimal import Decimal

import pytest

from app import create_app
from app.dominio import Producto
from app.persistencia import Repositorio, crear_motor

HORA_FIJA = datetime(2026, 12, 19, 12, 30, 0)

MENU_PRUEBA = [
    Producto("P01", "Lomo saltado", Decimal("32.00"), True),
    Producto("P02", "Ají de gallina", Decimal("28.50"), True),
    Producto("B01", "Chicha morada", Decimal("6.00"), False),
    Producto("B02", "Agua mineral", Decimal("4.00"), False),
]


def reloj_fijo() -> datetime:
    return HORA_FIJA


@pytest.fixture
def repositorio() -> Repositorio:
    repo = Repositorio(crear_motor("sqlite://"))
    for producto in MENU_PRUEBA:
        repo.guardar_producto(producto)
    return repo


@pytest.fixture
def app(repositorio):
    aplicacion = create_app("sqlite://")
    aplicacion.config["REPOSITORIO"] = repositorio
    aplicacion.config["RELOJ"] = reloj_fijo
    aplicacion.config["TESTING"] = True
    return aplicacion


@pytest.fixture
def cliente(app):
    return app.test_client()
