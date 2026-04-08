# Consulta ONPE

Aplicacion web en Flask para consultar, por DNI, informacion relacionada a miembro de mesa desde el portal ONPE:

- SI es miembro de mesa
- DNI
- Ubicacion (Region/provincia/distrito)
- Direccion del local de votacion

## Estructura

- `app.py`
- `requirements.txt`
- `Dockerfile`
- `Dockerfile.optimizado`
- `Dockerfile.multistage`
- `.dockerignore`

## Requisitos

- Docker Desktop instalado y funcionando

## Pasos de instalacion y ejecucion

### 1) Ir al proyecto

```bash
cd C:\Users\Jhnn\Music\nubes\lab4\caso2
```

### 2) Construir imagen base

```bash
docker build -t onpe-checker:v1 .
```

### 3) Ejecutar contenedor

```bash
docker run -d -p 5060:5000 --name onpe-checker-base onpe-checker:v1
docker ps
```

Abrir en navegador:

- [http://localhost:5060](http://localhost:5060)

Si tu navegador bloquea ese puerto en vista embebida, usa:

```bash
docker stop onpe-checker-base
docker rm onpe-checker-base
docker run -d -p 8080:5000 --name onpe-checker-base onpe-checker:v1
```

y abre [http://localhost:8080](http://localhost:8080)

### 4) Construir imagen optimizada

```bash
docker build -f Dockerfile.optimizado -t onpe-checker:v1-alpine .
```

### 5) Construir imagen multistage

```bash
docker build -f Dockerfile.multistage -t onpe-checker:v1-multistage .
```

### 6) Comparar tamanos e inspeccionar capas

```bash
docker images
docker history onpe-checker:v1
docker inspect onpe-checker:v1
```

### 7) Detener y eliminar contenedor

```bash
docker stop onpe-checker-base
docker rm onpe-checker-base
```

## API opcional

Tambien puedes consultar por API:

```bash
http://localhost:5060/api/consultar?dni=12345678
```

La consulta es automatica solo con DNI.
