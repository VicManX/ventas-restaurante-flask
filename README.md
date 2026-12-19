# ventas-restaurante-flask

Software del **departamento de ventas** de un restaurante ficticio (Sabores del Valle S.A.C.), construido sobre el caso académico «Software Restaurante» del curso Construcción de Software: menú y registro de pedidos desde la tableta del camarero, facturación con adaptador de impresión, configuración de mesas con datos de RR. HH. y resumen de ventas por mesa y periodo para el gerente.

Evaluación sustitutoria, desarrollo individual (el autor asume todos los roles). Python 3.11, Flask 3.1, SQLAlchemy 2.1, pytest 9.2; integración continua con GitHub Actions y PostgreSQL 16; imagen Docker.

## Versiones

| Etiqueta | Contenido | Requisitos (PA01) | Casos de prueba (PA01) |
| --- | --- | --- | --- |
| `v1.0` | Menú y registro de pedido con presupuesto inicial | RF-01, RF-02 | CP-01, CP-02, CP-03 |
| `v1.1` | Emisión de comprobante; falla de impresión sin duplicar; reintento | RF-04 | CP-05, CP-08 |
| `v1.2` | Mesas, asignación de camareros con datos de RR. HH.; resumen de ventas por mesa y periodo | RF-05, RF-06 | CP-06, CP-07 |

## Estructura

```text
app/
├── __init__.py        create_app(): fábrica Flask; DATABASE_URL o SQLite local; menú inicial
├── dominio.py         Producto, Pedido, DetallePedido y reglas (capa de dominio, sin Flask ni BD)
├── facturacion.py     Comprobante, puerto de impresión (ImpresoraSimulada), ServicioFacturacion
├── administracion.py  Mesa, AsignacionMesa, directorio de RR. HH. simulado, ServicioAdministracion
├── reportes.py        ServicioReportes: resumen de ventas por mesa y periodo
├── servicios.py       ServicioVentas: menú y registro de pedidos
├── persistencia.py    SQLAlchemy: entidades de tabla y Repositorio (traduce al dominio)
├── menu_inicial.py    datos ficticios de ejemplo
├── rutas.py           capa web (tableta del camarero y terminal de gerencia)
└── templates/, static/
tests/                 37 pruebas: dominio, servicios, rutas e integración con la base de datos
.github/workflows/ci.yml  flake8 + pytest (cobertura, JUnit XML) + PostgreSQL como servicio
Dockerfile, docker-compose.yml
```

## Ejecutar y probar en local

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
flake8 app tests
pytest --cov=app --cov-report=term-missing --junitxml=reports/junit.xml
flask --app app run            # http://127.0.0.1:5000 (SQLite en ventas.sqlite3)
```

Prueba de integración contra PostgreSQL (la misma que ejecuta la integración continua):

```bash
export DATABASE_URL=postgresql+psycopg://ventas:ventas@localhost:5432/ventas
pytest tests/test_integracion_bd.py
```

## Contenedor

```bash
docker build -t ventas-restaurante .
docker run --rm -p 5000:5000 ventas-restaurante        # SQLite dentro del contenedor
docker compose up --build                               # aplicación + PostgreSQL 16
```

## Ramas y versiones

`main` (versiones integradas, etiquetas `v1.x`), `develop` (integración) y una rama `feature/<nombre>` por historia, con un commit de pruebas en rojo seguido del commit que las pone en verde; cada rama se integra con `merge --no-ff`. La integración continua se ejecuta en cada *push* a `main`, `develop` y `feature/**`.

## Trazabilidad

Los identificadores RF-nn y CP-nn provienen del Producto Académico 01 del curso; los estados de pedido, detalle y comprobante siguen sus figuras 5 a 7. Los datos de la empresa, el menú y el personal son ficticios.
