"""Pruebas de la capa web (tableta del camarero) con el cliente de pruebas de Flask."""


def test_menu_muestra_productos_y_precios(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert "Lomo saltado" in html and "32.00" in html


def test_registrar_pedido_muestra_el_presupuesto_inicial(cliente):
    respuesta = cliente.post("/pedidos", data={
        "mesa": "4", "camarero_dni": "12345678",
        "cantidad_P01": "1", "cantidad_B01": "2",
    }, follow_redirects=True)
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "Presupuesto inicial" in html and "44.00" in html
    assert "2026-12-19 12:30" in html


def test_pedido_vacio_devuelve_mensaje_de_error(cliente):
    respuesta = cliente.post("/pedidos", data={"mesa": "4", "camarero_dni": "12345678"})
    assert respuesta.status_code == 400
    assert "al menos un producto" in respuesta.get_data(as_text=True)


def test_mesa_no_numerica_devuelve_mensaje_de_error(cliente):
    respuesta = cliente.post("/pedidos", data={"mesa": "x", "camarero_dni": "1",
                                               "cantidad_P01": "1"})
    assert respuesta.status_code == 400
