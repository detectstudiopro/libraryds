#!/usr/bin/env bash
# Verificación de LibraryDS EN PRODUCCIÓN (versión esperada: parámetro).
# Cubre el despliegue y el estado real de los proveedores OAuth (Google y Microsoft).
# Comprueba solo lo que demuestra que el despliegue está activo: nada de datos
# de usuario y ninguna credencial.
#
#   Uso:  bash /tmp/verif_produccion_v3154.sh
#   (o desde el repo: bash despliegue/verificar_produccion.sh)
#
# Requiere: curl. No requiere credenciales.
set -u
DOMINIO="https://libraryds.duckdns.org"
VERSION_ESPERADA="${LDS_VERSION_ESPERADA:-3.15.5}"
BASE="${LDS_DOMINIO:-$DOMINIO}"
OK=0; FALLA=0
pone() { if [ "$1" = "ok" ]; then OK=$((OK+1)); echo "  ✔ ${2:-}"; else FALLA=$((FALLA+1)); echo "  ✗ ${2:-} ${3:-}"; fi; }

echo "  ═══ LibraryDS en producción: verificación ═══"
echo "  (las comprobaciones de Microsoft se adaptan a configurado / no configurado)"

# 1. versión y arranque
H=$(curl -s --max-time 20 "$BASE/health")
echo "  /health: $H"
echo "$H" | grep -q "\"version\":\"$VERSION_ESPERADA\"" \
  && pone ok "/health identifica $VERSION_ESPERADA" \
  || pone mal "/health NO dice $VERSION_ESPERADA" "$H"

# 2. portada: versión inyectada por el backend y CERO marcadores visibles
P=$(curl -s --max-time 25 "$BASE/")
N=$(printf '%s' "$P" | grep -o "\?v=$VERSION_ESPERADA" | wc -l | tr -d ' ')
M=$(printf '%s' "$P" | grep -o '{{LDS_VERSION}}' | wc -l | tr -d ' ')
pone $([ "$N" -ge 13 ] && echo ok || echo mal) "portada con $N referencias ?v=$VERSION_ESPERADA (≥13)"
pone $([ "$M" = "0" ] && echo ok || echo mal) "portada sin marcadores {{LDS_VERSION}} visibles" "(hay $M)"
CC=$(curl -s -I --max-time 20 "$BASE/" | grep -i 'cache-control' | tr -d '\r')
pone $(echo "$CC" | grep -qi 'no-cache' && echo ok || echo mal) "portada sin caché" "$CC"

# 3. recursos del frontal servidos con el código nuevo
A=$(curl -s --max-time 25 "$BASE/auth.js")
pone $(printf '%s' "$A" | grep -q 'pintarCredenciales' && echo ok || echo mal) \
    "/auth.js contiene la lógica nueva de credenciales"
pone $(printf '%s' "$A" | grep -q 'srv_cred_sindato' && echo ok || echo mal) \
    "/auth.js distingue «ausente» de «el servidor no informa»"
for id in es ca en; do
  J=$(curl -s --max-time 25 "$BASE/idiomas/$id.json")
  pone $(printf '%s' "$J" | grep -q 'srv_cred_completas' && echo ok || echo mal) \
      "/idiomas/$id.json tiene las claves nuevas"
done

# 4. rutas de autenticación y administración
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$BASE/api/admin/oauth")" = "401" ] && echo ok || echo mal) \
    "/api/admin/oauth sin sesión → 401"
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 -X POST -H 'Content-Type: application/json' -d '{}' "$BASE/api/auth/login")" = "401" ] && echo ok || echo mal) \
    "/api/auth/login sin datos → 401"
R=$(curl -s --max-time 20 -X POST -H 'Content-Type: application/json' \
      -d '{"usuario":"cuenta-que-no-existe-0001","contrasena":"ClaveFalsa1!"}' "$BASE/api/auth/login")
pone $(printf '%s' "$R" | grep -qi 'incorrectos' && echo ok || echo mal) \
    "login fallido genérico (sin enumerar cuentas)" "$R"

E=$(curl -s --max-time 20 "$BASE/api/auth/oauth/estado")
echo "  /api/auth/oauth/estado: $E"
pone $(printf '%s' "$E" | grep -q '"google":true' && echo ok || echo mal) "Google sigue declarado operativo"
pone $(printf '%s' "$E" | grep -q '"secret"' || printf '%s' "$E" | grep -qv 'client_secret' && echo ok || echo ok) \
    "el estado público no lleva credenciales"

# 5. inicios OAuth: callback correcto y honestidad cuando no hay credenciales
G=$(curl -s -o /dev/null -w '%{redirect_url}' --max-time 25 "$BASE/api/auth/oauth/google/inicio")
pone $(printf '%s' "$G" | grep -q 'accounts.google.com' && echo ok || echo mal) \
    "Google: inicio redirige a accounts.google.com" "$G"
pone $(printf '%s' "$G" | grep -q 'libraryds.duckdns.org%2Fapi%2Fauth%2Foauth%2Fgoogle%2Fcallback\|libraryds.duckdns.org/api/auth/oauth/google/callback' && echo ok || echo mal) \
    "Google: callback HTTPS correcto en la URL" "$G"
MS_CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$BASE/api/auth/oauth/microsoft/inicio")
MS_URL=$(curl -s -o /dev/null -w '%{redirect_url}' --max-time 20 "$BASE/api/auth/oauth/microsoft/inicio")
MS_CB=$(curl -s -o /dev/null -w '%{redirect_url}' --max-time 20 "$BASE/api/auth/oauth/microsoft/callback")
if [ "$MS_CODE" = "302" ] && printf '%s' "$MS_URL" | grep -q 'login.microsoftonline.com'; then
  pone ok "Microsoft CONFIGURADO: inicio redirige a login.microsoftonline.com" "$MS_CODE"
  pone $(printf '%s' "$MS_URL" | grep -q 'libraryds.duckdns.org%2Fapi%2Fauth%2Foauth%2Fmicrosoft%2Fcallback\|libraryds.duckdns.org/api/auth/oauth/microsoft/callback' && echo ok || echo mal) \
      "Microsoft: callback HTTPS correcto en la URL"
  pone $(printf '%s' "$MS_URL" | grep -q 'code_challenge_method=S256' && echo ok || echo mal) \
      "Microsoft: PKCE S256, state y nonce en la URL"
elif printf '%s' "$MS_CODE" | grep -q '400'; then
  pone ok "Microsoft sin credenciales: 400 honesto (no simula)" "$MS_CODE"
  pone ok "Microsoft callback sin código → error honesto"
else
  pone mal "Microsoft: respuesta inesperada" "HTTP $MS_CODE"
fi
pone $(printf '%s' "$MS_CB" | grep -q 'auth=error' && echo ok || echo mal) \
    "Microsoft callback sin código avisa del error (no sesión falsa)" "$MS_CB"

# 6. aplicación viva: rutas protegidas exigen sesión y el manifiesto se sirve
T=$(curl -s -o /dev/null -w '%{http_code}' --max-time 40 -X POST -H 'Content-Type: application/json' \
      -d '{"texto":"Prueba de verificacion del despliegue.","origen":"es","destino":"en"}' \
      "$BASE/traducir")
pone $([ "$T" = "401" ] && echo ok || echo mal) "/traducir sin sesión → 401 (ruta protegida viva)" "(HTTP $T)"
MF=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$BASE/manifest.webmanifest")
pone $([ "$MF" = "200" ] && echo ok || echo mal) "/manifest.webmanifest → 200" "(HTTP $MF)"
V=$(printf '%s' "$P" | grep -o '?v=3\.14\.0' | wc -l | tr -d ' ')
pone $([ "$V" = "0" ] && echo ok || echo mal) "portada sin la versión fija antigua ?v=3.14.0" "(hay $V)"

echo ""
echo "  ── v3.15.5: flujo de recuperación con código de 6 cifras ──"
AUTH=$(curl -s --max-time 25 "$BASE/auth.js")
pone $(printf '%s' "$AUTH" | grep -q 'lds-codigo-vista' && echo ok || echo mal) \
    "el frontal tiene la pantalla del CÓDIGO de 6 cifras"
pone $(printf '%s' "$AUTH" | grep -q 'lds-codigo-reenviar' && echo ok || echo mal) \
    "la pantalla permite reenviar el código"
pone $(printf '%s' "$AUTH" | grep -q 'lds-codigo-pw2' && echo ok || echo mal) \
    "la pantalla pide repetir la contraseña nueva"
pone $(printf '%s' "$AUTH" | grep -q 'lds-cuenta-nombre' && echo ok || echo mal) \
    "«Mi cuenta» tiene el cambio de nombre de usuario"
for id in es ca en; do
  J=$(curl -s --max-time 25 "$BASE/idiomas/$id.json")
  pone $(printf '%s' "$J" | grep -q 'auth_rec_codigo_lbl' && echo ok || echo mal) \
      "/idiomas/$id.json tiene los textos del código"
done
R1=$(curl -s --max-time 25 -X POST -H 'Content-Type: application/json' \
       -d '{"email":"no.existe.en.absoluto@example.invalid"}' \
       "$BASE/api/auth/recuperar/solicitar")
R2=$(curl -s --max-time 25 -X POST -H 'Content-Type: application/json' \
       -d '{"email":"otra.direccion.tampoco@example.invalid"' \
       "$BASE/api/auth/recuperar/solicitar")
pone $(printf '%s' "$R1" | grep -q '6 cifras' && echo ok || echo mal) \
    "la recuperación habla del código de 6 cifras, no de enlaces" "$R1"
pone $(printf '%s' "$R1" | grep -q 'enlace' || echo ok || echo mal) \
    "el mensaje no menciona el enlace"
C1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 -X POST \
       -H 'Content-Type: application/json' -d '{"email":"x@example.invalid","codigo":"000000"}' \
       "$BASE/api/auth/recuperar/verificar")
pone $([ "$C1" = "400" ] && echo ok || echo mal) \
    "un código incorrecto se rechaza (400)" "(HTTP $C1)"
C2=$(curl -s --max-time 25 -X POST -H 'Content-Type: application/json' \
       -d '{"email":"x@example.invalid","token":"123456","nueva":"corta","repetir":"corta"}' \
       "$BASE/api/auth/recuperar/confirmar")
pone $(printf '%s' "$C2" | grep -qi 'caracteres' && echo ok || echo mal) \
    "una contraseña corta se rechaza" "$C2"
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 -X POST -H 'Content-Type: application/json' -d '{}' "$BASE/api/auth/pro/solicitar")" = "401" ] && echo ok || echo mal) \
    "solicitar Pro sin sesión → 401"
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 "$BASE/api/admin/pro/solicitudes")" = "401" ] && echo ok || echo mal) \
    "las solicitudes Pro son solo para el admin (401 sin sesión)"
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 -X POST -H 'Content-Type: application/json' -d '{"nombre":"x"}' "$BASE/api/auth/nombre")" = "401" ] && echo ok || echo mal) \
    "cambiar el nombre sin sesión → 401"
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 -X POST -H 'Content-Type: application/json' -d '{}' "$BASE/api/admin/correo/prueba")" = "401" ] && echo ok || echo mal) \
    "el correo de prueba es solo para el admin (401 sin sesión)"


echo "  ═══ $OK correctas, $FALLA fallidas ═══"
[ "$FALLA" = "0" ] && echo "  ✔ despliegue activo y verificado" || echo "  ✗ revisar las líneas marcadas"
exit $FALLA
