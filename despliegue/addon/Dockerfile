# LibraryDS en Home Assistant (add-on local; patrón del add-on de SkateDS).
#
# Imagen base oficial multi-arquitectura de Home Assistant. Se instala lo
# mínimo: Python + Flask + Pillow + tesseract (OCR) + certifi. El código real
# vive en la carpeta compartida (/share/libraryds/app), así que reconstruir
# la imagen casi nunca hace falta: actualizar es copiar ficheros y Reiniciar.
#
# pyspellchecker y pypdf no existen como paquetes Alpine: se instalan con pip.
# Sin pyspellchecker la corrección degrada con elegancia; SIN pypdf falla la
# carga de PDF en producción (bloqueante: la app no lee .pdf).
# El RTF se lee con un limpiador propio del backend: no hace falta striprtf.

FROM ghcr.io/home-assistant/base:3.21

RUN apk add --no-cache python3 py3-flask py3-flask-cors py3-pillow \
        py3-certifi py3-pip py3-lxml tzdata ca-certificates \
        tesseract-ocr tesseract-ocr-data-spa tesseract-ocr-data-eng \
        tesseract-ocr-data-cat \
    && pip3 install --no-cache-dir --break-system-packages \
        pyspellchecker python-docx pypdf cryptography

# Carpeta de DATOS de LibraryDS (usuarios, sesiones, claves Pro, clave IA,
# uploads, log). Está en /share para que Home Assistant la incluya en sus
# copias de seguridad y sobreviva a reinstalar el add-on.
ENV LDS_DATOS=/share/libraryds

# Copia del código dentro de la imagen: si algún día la carpeta compartida
# no estuviera disponible, la app todavía puede arrancar.
WORKDIR /app
COPY backend /app/backend
COPY frontend /app/frontend

COPY run.sh /
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]
