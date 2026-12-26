# LibraryDS — Desplegament 4.0.4 (2026-12-22)

Desplegament manual a producció (VPS, `/srv/apps/libraryds`, servei systemd
`libraryds`, sense timer de sincronització), des de la còpia local
`~/workspace/libraryds-audit/`. Versió anterior en producció: 4.0.3.
Dades d'usuaris no tocades.

## Còpia prèvia

- `/srv/copias/libraryds-4.0.3-20261222.tgz` (398 MB), creada abans de pujar
  res, excloent `venv`, `backend/datos`, `datos` i `archivos`.
- Verificat: dins la còpia, `libraryds/version.txt` diu `4.0.3` i no hi ha
  entrades de `venv/` ni de `backend/datos/`.

## Arxius pujats (scp)

- Arrel: `version.txt` (4.0.4), `CHANGELOG.md`
- `backend/`: `version.txt`, `formatos_texto.py`, `correccion.py`,
  `traductor.py`, `app.py`, `pruebas_v404.py`, `pruebas_formatos.py`,
  `pruebas_traduccion.py`
- `frontend/`: `i18n.js`, `script.js`, `style.css`,
  `idiomas/{es,ca,en}.json`, `manual/index.html`,
  `manual/img/*-ca.svg` i `*-en.svg` (14 nous)
- Propietat corregida a `albert:albert` i permisos 644 als SVG nous
  (havien quedat root 640).

## Verificació

- `systemctl restart libraryds` → servei `active` (gunicorn, usuari albert).
- `https://libraryds.duckdns.org/` → 200.
- `https://libraryds.duckdns.org/manual/index.html` → 200.
- `https://libraryds.duckdns.org/manual/img/esquema-flujo-ca.svg` → 200.
- `version.txt` i `backend/version.txt` en producció diuen `4.0.4`
  (llegits per SSH; per HTTPS `/version.txt` respon 401, no és públic).

## Regressió (tornar a 4.0.3)

La còpia exclou `venv` i les dades, que es queden a lloc; la regressió
restaura el codi 4.0.3 sobre la instal·lació existent:

```bash
tar xzf /srv/copias/libraryds-4.0.3-20261222.tgz -C /srv/apps
systemctl restart libraryds
```

Nota: els 14 SVG nous del manual (`*-ca.svg`, `*-en.svg`) i aquest document
no existien a 4.0.3 i quedarien a lloc després de la regressió; són
inofensius (la 4.0.3 no els referencia).
