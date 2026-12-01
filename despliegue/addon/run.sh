#!/usr/bin/with-contenv bash
# Arranque de LibraryDS dentro de Home Assistant (patrón del run.sh de SkateDS).
#
# El CÓDIGO se lee de /share/libraryds/app (actualizar = copiar + Reiniciar,
# sin reconstruir la imagen). Los DATOS viven en /share/libraryds y NUNCA se
# tocan al actualizar.
#
# Si /ssl tiene certificado de Let's Encrypt (add-on DuckDNS), se copia a
# /share/libraryds/tls y la app sirve HTTPS en el 5002. Si no, HTTP.

set -u

DATOS=/share/libraryds
CODIGO="$DATOS/app"

mkdir -p "$DATOS" "$CODIGO" "$DATOS/tls" "$DATOS/backend"

# Certificado (patrón renovar-cert.sh de SkateDS): copia atómica y discreta.
if [ -r /ssl/fullchain.pem ] && [ -r /ssl/privkey.pem ]; then
  head -c 15 /ssl/fullchain.pem 2>/dev/null | grep -q "BEGIN CERT" && \
  cp /ssl/fullchain.pem "$DATOS/tls/fullchain.pem.nuevo" 2>/dev/null && \
  cp /ssl/privkey.pem  "$DATOS/tls/privkey.pem.nuevo" 2>/dev/null && \
  chmod 600 "$DATOS/tls/privkey.pem.nuevo" 2>/dev/null && \
  mv "$DATOS/tls/fullchain.pem.nuevo" "$DATOS/tls/fullchain.pem" 2>/dev/null && \
  mv "$DATOS/tls/privkey.pem.nuevo"  "$DATOS/tls/privkey.pem" 2>/dev/null || true
fi

if [ -f "$CODIGO/backend/app.py" ]; then
  APP="$CODIGO"
else
  echo "Aviso: no hay código en $CODIGO; se usa la copia de la imagen."
  APP=/app
fi

export LDS_DATOS="$DATOS"
export LIBRARYDS_HOST=0.0.0.0
export LIBRARYDS_PORT=5002
export LDS_FRONTEND="$APP/frontend"
if [ -r "$DATOS/tls/fullchain.pem" ] && [ -r "$DATOS/tls/privkey.pem" ]; then
  export LDS_SSL_CERT="$DATOS/tls/fullchain.pem"
  export LDS_SSL_KEY="$DATOS/tls/privkey.pem"
fi

cd "$APP/backend" || exit 1

# El log va a la carpeta compartida: legible desde el PC por Samba. La línea
# del contenedor/IP sirve a los proxies (por ejemplo NGINX) para llegar a la app.
{
  echo "--- LibraryDS arrancado $(date -u +%Y-%m-%dT%H:%M:%SZ) desde $APP ---"
  echo "contenedor: $(hostname) — IP: $(hostname -i 2>/dev/null)"
} >> "$DATOS/app.log"

exec python3 -u app.py >> "$DATOS/app.log" 2>&1
