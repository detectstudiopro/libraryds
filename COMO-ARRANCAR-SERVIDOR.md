# CÓMO ARRANCAR EL SERVIDOR LOCAL DE LIBRARYDS

*(Nota escrita el 7 nov 2026 — versión local v3.0.4)*

## 1. Arrancar (un solo comando)

```bash
cd /Users/albertruiz/LibraryDS
nohup /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 backend/app.py > /tmp/lds_main.log 2>&1 &
```

## 2. Comprobar que está vivo

```bash
curl -s -m5 http://localhost:5002/health
```

Respuesta correcta: `{"status":"ok","version":"3.0.4"}`

Para ver el registro si algo falla: `tail -20 /tmp/lds_main.log`

## 3. Abrir la aplicación

**http://localhost:5002** (o `http://127.0.0.1:5002`)

Entrar con: usuario `adminlocal` · contraseña `AdminLocal123`
(si esa cuenta se perdió al reiniciar, crearla con:
`python3 backend/crear_admin.py adminlocal AdminLocal123`)

## 4. Pararlo

```bash
lsof -ti:5002 | xargs kill
```

## 5. Comprobaciones útiles

```bash
# baterías automáticas (todas deben pasar)
cd /Users/albertruiz/LibraryDS
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
for b in pruebas_regresion pruebas_aislamiento pruebas_auth_oauth pruebas_consolidacion \
         pruebas_free_trial pruebas_i18n pruebas_i18n_backend pruebas_auditoria_v2515 \
         pruebas_v270 pruebas_ocr_backend; do
  printf "%-24s " "$b:"; $PY backend/$b.py 2>&1 | grep -E "Pasadas:|TODO OK" | tail -1
done
node backend/pruebas_ocr.js 2>&1 | tail -1

# ficheros de prueba para el OCR (están en ~/Desktop/Textos_prova/)
ls ~/Desktop/Textos_prova/{IMG_2730.HEIC,mejor.HEIC,mejor.vision.jpg,mejor_recortada.png,mejor_recortada.pdf}
```

## 6. Estado conocido

- **Local**: v3.0.4 · servidor puerto **5002** · datos en `/Users/albertruiz/LibraryDS/backend/`.
- **Producción**: v3.0.3 en la Pi (`https://libraryds.duckdns.org:5002`) — **no tocar sin autorización**.
- El add-on `local_libraryds` de la Pi estaba **caído por OOM** (memoria) cuando dejaste el Mac.
