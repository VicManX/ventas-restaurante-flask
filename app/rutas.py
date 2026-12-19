"""Capa de presentación: tableta del camarero (menú y registro de pedidos)."""
from datetime import datetime

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from app.administracion import DirectorioPersonalSimulado, ServicioAdministracion
from app.dominio import ReglaDeNegocioError
from app.facturacion import ImpresoraSimulada, ServicioFacturacion
from app.reportes import ServicioReportes
from app.servicios import ServicioVentas

bp = Blueprint("ventas", __name__)


def servicio() -> ServicioVentas:
    return ServicioVentas(current_app.config["REPOSITORIO"],
                          current_app.config.get("RELOJ", datetime.now))


def facturacion() -> ServicioFacturacion:
    impresora = current_app.config.setdefault("IMPRESORA", ImpresoraSimulada())
    return ServicioFacturacion(current_app.config["REPOSITORIO"], impresora,
                               current_app.config.get("RELOJ", datetime.now))


def administracion() -> ServicioAdministracion:
    directorio = current_app.config.setdefault("DIRECTORIO", DirectorioPersonalSimulado())
    return ServicioAdministracion(current_app.config["REPOSITORIO"], directorio)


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


@bp.post("/pedidos/<int:pedido_id>/comprobante")
def emitir_comprobante(pedido_id: int):
    try:
        comprobante = facturacion().emitir_comprobante(pedido_id, request.form.get("tipo", ""))
    except ReglaDeNegocioError as e:
        return render_template("error.html", mensaje=str(e)), 400
    return redirect(url_for("ventas.ver_comprobante", comprobante_id=comprobante.id))


@bp.get("/comprobantes/<int:comprobante_id>")
def ver_comprobante(comprobante_id: int):
    comprobante = current_app.config["REPOSITORIO"].obtener_comprobante(comprobante_id)
    if comprobante is None:
        return render_template("error.html", mensaje="El comprobante no existe."), 404
    pedido = servicio().obtener_pedido(comprobante.pedido_id)
    return render_template("comprobante.html", comprobante=comprobante, pedido=pedido)


@bp.post("/comprobantes/<int:comprobante_id>/reimprimir")
def reimprimir(comprobante_id: int):
    try:
        facturacion().reintentar_impresion(comprobante_id)
    except ReglaDeNegocioError as e:
        return render_template("error.html", mensaje=str(e)), 404
    return redirect(url_for("ventas.ver_comprobante", comprobante_id=comprobante_id))


@bp.get("/administracion")
def ver_administracion():
    repo = current_app.config["REPOSITORIO"]
    return render_template("administracion.html", mesas=repo.listar_mesas(),
                           asignaciones=repo.listar_asignaciones(), error=None)


@bp.post("/administracion/mesas")
def configurar_mesas():
    try:
        administracion().configurar_mesas(int(request.form.get("numero_mesas", "")))
    except (ValueError, ReglaDeNegocioError) as e:
        return render_template("error.html", mensaje=f"Número de mesas inválido. {e}"), 400
    return redirect(url_for("ventas.ver_administracion"))


@bp.post("/administracion/asignaciones")
def asignar_mesa():
    datos = request.form
    try:
        administracion().asignar_mesa(
            mesa=int(datos.get("mesa", "")), camarero_dni=datos.get("camarero_dni", ""),
            inicio=datetime.fromisoformat(datos.get("inicio", "")),
            fin=datetime.fromisoformat(datos.get("fin", "")))
    except (ValueError, ReglaDeNegocioError) as e:
        return render_template("error.html", mensaje=f"Asignación inválida. {e}"), 400
    return redirect(url_for("ventas.ver_administracion"))


@bp.get("/reportes/ventas")
def reporte_ventas():
    inicio_txt = request.args.get("inicio", "")
    fin_txt = request.args.get("fin", "")
    if not inicio_txt and not fin_txt:
        return render_template("reporte.html", resumen=None, inicio="", fin="", error=None)
    try:
        inicio, fin = datetime.fromisoformat(inicio_txt), datetime.fromisoformat(fin_txt)
    except ValueError:
        return render_template("reporte.html", resumen=None, inicio=inicio_txt, fin=fin_txt,
                               error="Las fechas del periodo no son válidas."), 400
    resumen = ServicioReportes(current_app.config["REPOSITORIO"]).resumen_ventas(inicio, fin)
    return render_template("reporte.html", resumen=resumen, inicio=inicio_txt, fin=fin_txt,
                           error=None)
