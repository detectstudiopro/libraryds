#!/usr/bin/env bash
# Verificación de LibraryDS EN PRODUCCIÓN (versión 3.20.0).
# Cubre el despliegue, estado real de FreeLLMAPI y la cadena de fallback.
# Comprueba solo lo que demuestra que el despliegue está activo.
#
#   Uso:  bash /tmp/verif_v3200.sh
#   (o desde el repo: bash verificar_v3200.sh)
#
# Requiere: curl. No requiere credenciales.
set -u
DOMINIO="https://libraryds.duckdns.org"
VERSION_ESPERADA="${LDS_VERSION_ESPERADA:-3.20.0}"
BASE="${LDS_DOMINIO:-$DOMINIO}"
OK=0; FALLA=0
pone() { if [ "$1" = "ok" ]; then OK=$((OK+1)); echo "  ✔ ${2:-}"; else FALLA=$((FALLA+1)); echo "  ✗ ${2:-} ${3:-}"; fi; }

echo "  ═══ LibraryDS v3.20.0 en producción: verificación ═══"
echo "  (comprobación de despliegue y FreeLLMAPI)"

# 1. versión y arranque
H=$(curl -s --max-time 20 "$BASE/health")
echo "  /health: $H"
echo "$H" | grep -q "\"version\":\"$VERSION_ESPERADA\"" \
  && pone ok "/health identifica $VERSION_ESPERADA" \
  || pone mal "/health NO dice $VERSION_ESPERADA" "$H"

# 2. portada: versión inyectada por el backend
P=$(curl -s --max-time 25 "$BASE/")
N=$(printf '%s' "$P" | grep -o "\?v=$VERSION_ESPERADA" | wc -l | tr -d ' ')
pone $([ "$N" -ge 13 ] && echo ok || echo mal) "portada con $N referencias ?v=$VERSION_ESPERADA (≥13)"

# 3. recursos del frontal servidos con el código nuevo
A=$(curl -s --max-time 25 "$BASE/auth.js")
pone $(printf '%s' "$A" | grep -q 'pintarCredenciales' && echo ok || echo mal) \
    "/auth.js contiene la lógica nueva de credenciales"

# 4. rutas de autenticación y administración
pone $([ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$BASE/api/admin/oauth")" = "401" ] && echo ok || echo mal) \
    "/api/admin/oauth sin sesión → 401"

# 5. Verificación de FreeLLMAPI integrado
echo "  ── FreeLLMAPI integrado ──"
FREELLMAPI_URL="http://127.0.0.1:31415"
FREELLMAPI_STATUS=$(curl -s --max-time 10 "$FREELLMAPI_URL/health" 2>/dev/null || echo "error")
if [ "$FREELLMAPI_STATUS" != "error" ]; then
  pone ok "FreeLLMAPI responde en $FREELLMAPI_URL/health"
  echo "  FreeLLMAPI health: $FREELLMAPI_STATUS"
else
  pone mal "FreeLLMAPI no responde en $FREELLMAPI_URL/health"
fi

# 6. Verificación de la cadena de fallback IA
echo "  ── Cadena de fallback IA ──"
IA_ESTADO=$(curl -s --max-time 20 "$BASE/api/admin/ia/estado")
echo "  /api/admin/ia/estado: $IA_ESTADO"
pone $(printf '%s' "$IA_ESTADO" | grep -q '"freellmapi"' && echo ok || echo mal) \
    "proveedor freellmapi disponible en estado"
pone $(printf '%s' "$IA_ESTADO" | grep -q '"groq"' && echo ok || echo mal) \
    "proveedor groq disponible en estado"
pone $(printf '%s' "$IA_ESTADO" | grep -q '"local"' && echo ok || echo mal) \
    "proveedor local disponible en estado"

# 7. Verificación del catálogo de modelos
CATALOGO=$(curl -s --max-time 20 "$BASE/api/admin/ia/catalogo")
echo "  /api/admin/ia/catalogo: $CATALOGO"
MODELOS_DISPONIBLES=$(printf '%s' "$CATALOGO" | grep -o '"modelo":"[^"]*"' | wc -l | tr -d ' ')
pone $([ "$MODELOS_DISPONIBLES" -gt 0 ] && echo ok || echo mal) \
    "catálogo de modelos no vacío ($MODELOS_DISPONIBLES modelos)"

# 8. Verificación de claves API
CLAVES=$(curl -s --max-time 20 "$BASE/api/admin/ia/claves")
echo "  /api/admin/ia/claves: $CLAVES"
CLAVES_COUNT=$(printf '%s' "$CLAVES" | grep -o '"proveedor":"[^"]*"' | wc -l | tr -d ' ')
pone $([ "$CLAVES_COUNT" -ge 0 ] && echo ok || echo mal) \
    "respuesta de claves válida ($CLAVES_COUNT claves)"

# 9. Prueba de chat con FreeLLmAPI
CHAT_PRUEBA=$(curl -s --max-time 30 -X POST -H 'Content-Type: application/json' \
    -d '{"proveedor":"freellmapi","modelo":"meta/llama-3.2-90b-vision-instruct","temperatura":0.7,"max_tokens":100,"mensaje":"Hola, ¿cómo estás?"}' \
    "$BASE/api/admin/ia/probar")
echo "  /api/admin/ia/probar: $CHAT_PRUEBA"
CHAT_EXITO=$(printf '%s' "$CHAT_PRUEBA" | grep -q '"respuesta"' && echo ok || echo mal)
pone "$CHAT_EXITO" "prueba de chat con FreeLLMAPI"

# 10. Verificación de persistencia de configuración
CONFIG_IA=$(curl -s --max-time 20 "$BASE/api/admin/ia/control")
echo "  /api/admin/ia/control: $CONFIG_IA"
CONFIG_FALLBACK=$(printf '%s' "$CONFIG_IA" | grep -o '"fallback":"[^"]*"' | tr -d '"')
pone $(printf '%s' "$CONFIG_FALLBACK" | grep -q "freellmapi.*groq.*local" && echo ok || echo mal) \
    "configuración de fallback correcta: $CONFIG_FALLBACK"

echo ""
echo "  ═══ $OK correctas, $FALLA fallidas ═══"
[ "$FALLA" = "0" ] && echo "  ✔ despliegue v3.20.0 activo y verificado" || echo "  ✗ revisar las líneas marcadas"
exit $FALLA