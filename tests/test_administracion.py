"""Pruebas de administración de mesas y camareros (RF-05).

Trazabilidad: CP-06 de PA01. Objetivo: la asignación conserva el periodo y usa datos
verificados de RR. HH. Principio: el subsistema de RR. HH. es un doble (directorio simulado).
Procedimiento: configurar mesas, asignar un camarero con periodo, verificar lo conservado.
"""
from datetime import datetime

import pytest

from app.administracion import DirectorioPersonalSimulado, ServicioAdministracion
from app.dominio import ReglaDeNegocioError

INICIO = datetime(2026, 12, 14, 0, 0)
FIN = datetime(2026, 12, 20, 23, 59)


@pytest.fixture
def administracion(repositorio):
    directorio = DirectorioPersonalSimulado({
        "12345678": ("Ana", "Quispe Rojas"),
        "87654321": ("Luis", "Mamani Flores"),
    })
    return ServicioAdministracion(repositorio, directorio)


def test_configurar_mesas_crea_las_mesas_numeradas(repositorio, administracion):
    administracion.configurar_mesas(3)
    assert [m.numero for m in repositorio.listar_mesas()] == [1, 2, 3]


def test_cp06_asignacion_conserva_periodo_y_datos_verificados(repositorio, administracion):
    administracion.configurar_mesas(2)
    asignacion = administracion.asignar_mesa(mesa=2, camarero_dni="12345678",
                                             inicio=INICIO, fin=FIN)
    guardadas = repositorio.listar_asignaciones()
    assert len(guardadas) == 1
    assert guardadas[0].mesa == 2 and guardadas[0].camarero_dni == "12345678"
    assert guardadas[0].inicio == INICIO and guardadas[0].fin == FIN
    assert asignacion.camarero_nombre == "Ana Quispe Rojas"


def test_cp06_dni_no_registrado_en_rrhh_es_rechazado(administracion):
    administracion.configurar_mesas(1)
    with pytest.raises(ReglaDeNegocioError):
        administracion.asignar_mesa(mesa=1, camarero_dni="00000000", inicio=INICIO, fin=FIN)


def test_mesa_inexistente_es_rechazada(administracion):
    administracion.configurar_mesas(1)
    with pytest.raises(ReglaDeNegocioError):
        administracion.asignar_mesa(mesa=9, camarero_dni="12345678", inicio=INICIO, fin=FIN)


def test_periodo_invertido_es_rechazado(administracion):
    administracion.configurar_mesas(1)
    with pytest.raises(ReglaDeNegocioError):
        administracion.asignar_mesa(mesa=1, camarero_dni="12345678", inicio=FIN, fin=INICIO)


def test_terminal_de_gerencia_configura_y_asigna(cliente):
    respuesta = cliente.post("/administracion/mesas", data={"numero_mesas": "2"},
                             follow_redirects=True)
    assert respuesta.status_code == 200
    respuesta = cliente.post("/administracion/asignaciones", data={
        "mesa": "1", "camarero_dni": "12345678",
        "inicio": "2026-12-14T00:00", "fin": "2026-12-20T23:59"}, follow_redirects=True)
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200 and "Ana Quispe Rojas" in html
