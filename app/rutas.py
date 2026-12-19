"""Capa de presentación: tableta del camarero (menú y registro de pedidos)."""
from datetime import datetime

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from app.dominio import ReglaDeNegocioError
from app.servicios import ServicioVentas

bp = Blueprint("ventas", __name__)


def servicio() -> ServicioVentas:
    return ServicioVentas(current_app.config["REPOSITORIO"],
                          current_app.config.get("RELOJ", datetime.now))


@bp.get("/")
def menu():
    return render_template("menu.html", productos=servicio().menu(), error=None)


@bp.post("/pedidos")
def registrar_pedido():
    datos = request.form
    try:
        mesa = int(datos.get("mesa", ""))
        camarero_dni = datos.get("camarero_dni", "").strip()
        if not camarero_dni:
            raise ValueError
        lineas = []
        for clave, valor in datos.items():
            if clave.startswith("cantidad_") and valor.strip():
                lineas.append((clave.removeprefix("cantidad_"), int(valor)))
    except ValueError:
        return render_template("menu.html", productos=servicio().menu(),
                               error="Mesa, DNI y cantidades deben ser valores válidos."), 400
    try:
        pedido = servicio().registrar_pedido(mesa, camarero_dni, lineas)
    except ReglaDeNegocioError as e:
        return render_template("menu.html", productos=servicio().menu(), error=str(e)), 400
    return redirect(url_for("ventas.ver_pedido", pedido_id=pedido.id))


@bp.get("/pedidos/<int:pedido_id>")
def ver_pedido(pedido_id: int):
    try:
        pedido = servicio().obtener_pedido(pedido_id)
    except ReglaDeNegocioError as e:
        return render_template("error.html", mensaje=str(e)), 404
    return render_template("pedido.html", pedido=pedido)
