"""Fábrica de la aplicación Flask del módulo de ventas del restaurante."""
import os

from flask import Flask

from app.persistencia import Repositorio, crear_motor


def create_app(url_bd: str | None = None) -> Flask:
    """Crea la aplicación. La base de datos se toma de ``url_bd`` o de ``DATABASE_URL``;
    por defecto, SQLite en archivo local."""
    app = Flask(__name__)
    url = url_bd or os.environ.get("DATABASE_URL", "sqlite:///ventas.sqlite3")
    motor = crear_motor(url)
    repositorio = Repositorio(motor)
    app.config["REPOSITORIO"] = repositorio
    from app.menu_inicial import cargar_si_vacio
    cargar_si_vacio(repositorio)

    from app.rutas import bp
    app.register_blueprint(bp)
    return app
