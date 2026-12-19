# Imagen del módulo de ventas del restaurante.
# Construir:  docker build -t ventas-restaurante .
# Ejecutar:   docker run --rm -p 5000:5000 ventas-restaurante   → http://localhost:5000
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
RUN useradd --create-home appuser && chown appuser /app
USER appuser
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:create_app()"]
