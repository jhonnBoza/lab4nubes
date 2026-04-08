FROM python:3.11-slim

LABEL maintainer="jhnnvxz"
LABEL description="Caso 2 - Consulta ONPE miembro de mesa"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 5000
CMD ["python", "app.py"]
