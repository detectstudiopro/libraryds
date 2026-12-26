# LibraryDS — Desplegament 4.0.5 (2026-12-22)

Desplegament manual a producció (VPS, `/srv/apps/libraryds`, servei systemd
`libraryds`, sense timer de sincronització), des de la còpia local
`~/workspace/libraryds-audit/`. Versió anterior en producció: 4.0.4.
Dades d'usuaris no tocades.

## Què arregla

- **Escriptor, desar elements**: en crear un element nou (Personatges,
  Llocs, Objectes, Cronologia) sortia «Tipo de elemento no válido.» i no
  es desava res. Causa: el formulari (`frontend/escritor.js`) no enviava
  el camp `tipo` i el servidor l'exigeix en crear (editar sí que
  funcionava). Ara l'envia, i el servidor (`backend/escritor.py`)
  normalitza alias en plural/català (`personatges`, `llocs`, `objectes`,
  `cronologia`…) desant sempre el tipus canònic.
- **Escenes del manuscrit**: etiqueta «Objectiu narrative» →
  «Objectiu narratiu» (revisades les 197 etiquetes `esc_*` en català;
  també «descubriment» → «descobriment» i «Es guardà» → «S'ha desat»).
  Els camps Escena/Objectiu sortien petits i desalineats perquè
  `.esc-escena input` no tenia estil; ara amplada completa com la resta
  de camps del formulari (`frontend/style.css`).

## Còpia prèvia

- `/srv/copias/libraryds-4.0.4-20261222.tgz` (398 MB), creada abans de
  pujar res, excloent `venv`, `backend/datos`, `datos` i `archivos`.
- Verificat: dins la còpia, `libraryds/version.txt` diu `4.0.4` i no hi
  ha entrades de `venv/` ni de `backend/datos/`.

## Arxius pujats (scp)

- Arrel: `version.txt` (4.0.5), `CHANGELOG.md`
- `backend/`: `version.txt`, `escritor.py`, `pruebas_v405.py` (nou)
- `frontend/`: `escritor.js`, `style.css`, `idiomas/ca.json`
- Propietat `albert:albert` i permisos 644 a tots.

## Verificació

- Local: `backend/pruebas_v405.py` 26/26 (crear un element de cada tipus
  amb la seva fitxa com ho envia el formulari, recuperar-lo, editar-lo,
  alias, rebuig de tipus invàlids, etiqueta i CSS d'escenes); bateria
  d'Escriptor `backend/pruebas_escritor.py` 66/66; `node --check` i
  `py_compile` nets.
- Producció: `systemctl restart libraryds` → servei `active`;
  `https://libraryds.duckdns.org/` → 200; `escritor.js?v=4.0.5` servit
  conté `tipo: tipo`; `idiomas/ca.json` servit conté «Objectiu narratiu»;
  `version.txt` i `backend/version.txt` en producció diuen `4.0.5`
  (llegits per SSH; per HTTPS `/version.txt` respon 401, no és públic).
- Pendent: que Albert desi un element nou a Personatges i vegi les
  escenes alineades al seu navegador (cal recarregar per agafar el JS nou).

## Regressió (tornar a 4.0.4)

La còpia exclou `venv` i les dades, que es queden a lloc; la regressió
restaura el codi 4.0.4 sobre la instal·lació existent:

```bash
tar xzf /srv/copias/libraryds-4.0.4-20261222.tgz -C /srv/apps
systemctl restart libraryds
```

Nota: `backend/pruebas_v405.py` i aquest document no existien a 4.0.4 i
quedarien a lloc després de la regressió; són inofensius.
