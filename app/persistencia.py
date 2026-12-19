"""Infraestructura: persistencia con SQLAlchemy. Las entidades de tabla se traducen al
dominio en el repositorio, de modo que el dominio no depende de la base de datos."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (Boolean, DateTime, ForeignKey, Integer, Numeric, String, create_engine,
                        select)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from app.dominio import DetallePedido, Pedido, Producto


class Base(DeclarativeBase):
    pass


class ProductoEntidad(Base):
    __tablename__ = "productos"
    codigo: Mapped[str] = mapped_column(String(10), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80))
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    requiere_preparacion: Mapped[bool] = mapped_column(Boolean)


class PedidoEntidad(Base):
    __tablename__ = "pedidos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mesa: Mapped[int] = mapped_column(Integer)
    camarero_dni: Mapped[str] = mapped_column(String(15))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String(20))
    detalles: Mapped[list["DetalleEntidad"]] = relationship(
        cascade="all, delete-orphan", order_by="DetalleEntidad.id")


class DetalleEntidad(Base):
    __tablename__ = "detalles_pedido"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"))
    producto_codigo: Mapped[str] = mapped_column(String(10))
    nombre: Mapped[str] = mapped_column(String(80))
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    cantidad: Mapped[int] = mapped_column(Integer)
    hora_peticion: Mapped[datetime] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String(20))


class ComprobanteEntidad(Base):
    __tablename__ = "comprobantes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), unique=True)
    tipo: Mapped[str] = mapped_column(String(10))
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String(20))


class MesaEntidad(Base):
    __tablename__ = "mesas"
    numero: Mapped[int] = mapped_column(Integer, primary_key=True)


class AsignacionEntidad(Base):
    __tablename__ = "asignaciones_mesa"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mesa: Mapped[int] = mapped_column(ForeignKey("mesas.numero"))
    camarero_dni: Mapped[str] = mapped_column(String(15))
    camarero_nombre: Mapped[str] = mapped_column(String(120))
    inicio: Mapped[datetime] = mapped_column(DateTime)
    fin: Mapped[datetime] = mapped_column(DateTime)


def crear_motor(url: str):
    """Motor SQLAlchemy; SQLite en memoria comparte una sola conexión entre sesiones."""
    if url == "sqlite://":
        from sqlalchemy.pool import StaticPool
        return create_engine(url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    return create_engine(url)


class Repositorio:
    """Repositorio de productos y pedidos (contratos de PA01, §3.3)."""

    def __init__(self, motor):
        self.motor = motor
        Base.metadata.create_all(motor)

    def reiniciar(self) -> None:
        Base.metadata.drop_all(self.motor)
        Base.metadata.create_all(self.motor)

    # --- productos (RF-01) ---
    def guardar_producto(self, producto: Producto) -> None:
        with Session(self.motor) as sesion:
            sesion.merge(ProductoEntidad(codigo=producto.codigo, nombre=producto.nombre,
                                         precio=producto.precio,
                                         requiere_preparacion=producto.requiere_preparacion))
            sesion.commit()

    def listar_productos(self) -> list[Producto]:
        with Session(self.motor) as sesion:
            filas = sesion.scalars(select(ProductoEntidad).order_by(ProductoEntidad.codigo))
            return [self._a_producto(f) for f in filas]

    def obtener_producto(self, codigo: str) -> Producto | None:
        with Session(self.motor) as sesion:
            fila = sesion.get(ProductoEntidad, codigo)
            return self._a_producto(fila) if fila else None

    # --- pedidos (RF-02) ---
    def guardar_pedido(self, pedido: Pedido) -> Pedido:
        with Session(self.motor) as sesion:
            entidad = PedidoEntidad(mesa=pedido.mesa, camarero_dni=pedido.camarero_dni,
                                    fecha_hora=pedido.fecha_hora, estado=pedido.estado)
            if pedido.id is not None:
                entidad.id = pedido.id
                entidad = sesion.merge(entidad)
                entidad.detalles.clear()
            for d in pedido.detalles:
                entidad.detalles.append(DetalleEntidad(
                    producto_codigo=d.producto_codigo, nombre=d.nombre,
                    precio_unitario=d.precio_unitario, cantidad=d.cantidad,
                    hora_peticion=d.hora_peticion, estado=d.estado))
            sesion.add(entidad)
            sesion.commit()
            pedido.id = entidad.id
            return pedido

    def obtener_pedido(self, pedido_id: int) -> Pedido | None:
        with Session(self.motor) as sesion:
            fila = sesion.get(PedidoEntidad, pedido_id)
            return self._a_pedido(fila) if fila else None

    # --- comprobantes (RF-04) ---
    def guardar_comprobante(self, comprobante):
        from app.facturacion import Comprobante  # evita la dependencia circular
        assert isinstance(comprobante, Comprobante)
        with Session(self.motor) as sesion:
            entidad = ComprobanteEntidad(pedido_id=comprobante.pedido_id, tipo=comprobante.tipo,
                                         total=comprobante.total,
                                         fecha_hora=comprobante.fecha_hora,
                                         estado=comprobante.estado)
            if comprobante.id is not None:
                entidad.id = comprobante.id
                entidad = sesion.merge(entidad)
            sesion.add(entidad)
            sesion.commit()
            comprobante.id = entidad.id
            return comprobante

    def obtener_comprobante(self, comprobante_id: int):
        with Session(self.motor) as sesion:
            fila = sesion.get(ComprobanteEntidad, comprobante_id)
            return self._a_comprobante(fila) if fila else None

    def listar_comprobantes(self) -> list:
        with Session(self.motor) as sesion:
            filas = sesion.scalars(select(ComprobanteEntidad).order_by(ComprobanteEntidad.id))
            return [self._a_comprobante(f) for f in filas]

    def ventas_por_mesa(self, inicio: datetime, fin: datetime) -> list[tuple[int, Decimal]]:
        """Pares (mesa, total) de los comprobantes emitidos en el periodo (RF-06)."""
        with Session(self.motor) as sesion:
            consulta = (select(PedidoEntidad.mesa, ComprobanteEntidad.total)
                        .join(PedidoEntidad, PedidoEntidad.id == ComprobanteEntidad.pedido_id)
                        .where(ComprobanteEntidad.fecha_hora >= inicio,
                               ComprobanteEntidad.fecha_hora <= fin)
                        .order_by(PedidoEntidad.mesa, ComprobanteEntidad.id))
            return [(mesa, Decimal(total)) for mesa, total in sesion.execute(consulta)]

    # --- mesas y asignaciones (RF-05) ---
    def guardar_mesas(self, mesas) -> None:
        with Session(self.motor) as sesion:
            for mesa in mesas:
                sesion.merge(MesaEntidad(numero=mesa.numero))
            sesion.commit()

    def listar_mesas(self) -> list:
        from app.administracion import Mesa
        with Session(self.motor) as sesion:
            filas = sesion.scalars(select(MesaEntidad).order_by(MesaEntidad.numero))
            return [Mesa(f.numero) for f in filas]

    def guardar_asignacion(self, asignacion):
        with Session(self.motor) as sesion:
            entidad = AsignacionEntidad(mesa=asignacion.mesa, camarero_dni=asignacion.camarero_dni,
                                        camarero_nombre=asignacion.camarero_nombre,
                                        inicio=asignacion.inicio, fin=asignacion.fin)
            sesion.add(entidad)
            sesion.commit()
            asignacion.id = entidad.id
            return asignacion

    def listar_asignaciones(self) -> list:
        from app.administracion import AsignacionMesa
        with Session(self.motor) as sesion:
            filas = sesion.scalars(select(AsignacionEntidad).order_by(AsignacionEntidad.id))
            return [AsignacionMesa(mesa=f.mesa, camarero_dni=f.camarero_dni,
                                   camarero_nombre=f.camarero_nombre, inicio=f.inicio,
                                   fin=f.fin, id=f.id) for f in filas]

    # --- traducción entidad → dominio ---
    @staticmethod
    def _a_comprobante(f: ComprobanteEntidad):
        from app.facturacion import Comprobante
        return Comprobante(pedido_id=f.pedido_id, tipo=f.tipo, total=Decimal(f.total),
                           fecha_hora=f.fecha_hora, estado=f.estado, id=f.id)

    @staticmethod
    def _a_producto(f: ProductoEntidad) -> Producto:
        return Producto(f.codigo, f.nombre, Decimal(f.precio), f.requiere_preparacion)

    @staticmethod
    def _a_pedido(f: PedidoEntidad) -> Pedido:
        pedido = Pedido(mesa=f.mesa, camarero_dni=f.camarero_dni, fecha_hora=f.fecha_hora,
                        id=f.id, estado=f.estado)
        pedido.detalles = [DetallePedido(
            producto_codigo=d.producto_codigo, nombre=d.nombre,
            precio_unitario=Decimal(d.precio_unitario), cantidad=d.cantidad,
            hora_peticion=d.hora_peticion, estado=d.estado) for d in f.detalles]
        return pedido
