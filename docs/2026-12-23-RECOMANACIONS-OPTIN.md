# LibraryDS — Recomanacions setmanals amb opt-in (activades)

Data: 23 de desembre de 2026
Ordre d'Albert: activar les recomanacions setmanals **només per a
usuaris que s'hi apuntin dins l'app**.
Estat: **fet i provat en local, llest per desplegar com a prova
controlada. Res desplegat per aquest flux, cap correu real enviat.**

## Què s'ha activat

- **Opt-in explícit, desactivat per defecte**: ningú rep correu si no
  s'apunta ell mateix. Calen les dues coses desades per l'usuari:
  `activo: True` + `correo_consentimiento: True`. `activo: None`
  (no preguntat) i `False` (ha dit que no) queden fora, sempre.
- **UI ca/es/en** (Escriptor → Assistent → Anàlisi, panell de la nit):
  - «Apunta'm: vull el correu setmanal» desa opt-in + consentiment +
    idioma de la interfície, amb confirmació visible.
  - «Dóna'm de baixa» apaga opt-in i consentiment, amb confirmació.
  - Nota clara: sense apuntar-se, cap correu; baixa quan vulguis,
    aquí o des del correu.
- **Enviament setmanal** (`backend/recomendaciones_envio.py`, nou):
  fil programador com el de Novedades; dilluns a partir de les 09:00
  hora de Barcelona, amb recuperació la resta de la setmana si el
  servidor estava apagat. **Un correu per setmana ISO i usuari**
  (`ultimo_envio_semana` només es marca amb enviament confirmat;
  repetir el cicle no reenvia; sense SMTP no es marca i es reintenta).
- **Destinataris fail-closed**: compte activa amb correu, opt-in
  complet, no de baixa global de correu (`correo_envio.esta_en_baja`),
  no enviat aquesta setmana. Qualsevol dubte deixa l'usuari fora.
- **Correu** pel camí existent `correo_envio.enviar_a`: CCO, logo,
  enllaç de baixa d'un clic (List-Unsubscribe), cos amb el ganxo
  d'anàlisi en l'idioma de l'usuari i peu de baixa. Llibre diferent
  cada setmana (rotació amb historial, sense repetir fins a exhaurir).
- **Mode prova**: `ciclo(modo_prueba=True)` o `LDS_RECO_PRUEBA=1`
  executa tot el cicle i retorna a qui s'enviaria i què, sense que
  surti cap correu real ni es marqui cap setmana.

## Fitxers

- `backend/recomendaciones_envio.py` — nou (cicle, destinataris,
  programació, mode prova).
- `backend/recomendaciones.py` — estat amb `ultimo_envio_semana/ts`
  preservats en normalitzar.
- `backend/app.py` — `correo_activado: True` a les rutes de
  recomanació (global activat, consentiment per usuari mana) i
  arrencada del fil al costat del de Novedades.
- `frontend/escritor.js` — apuntar-se/baixa amb consentiment i idioma.
- `frontend/idiomas/{ca,es,en}.json` — textos nous + confirmacions
  d'alta/baixa; paritat 1.638 claus ×3.
- `backend/pruebas_recomendaciones_optin.py` — proves noves.
- `backend/pruebas_llengua_recomanacions.py` — dues assercions
  actualitzades al nou comportament ordenat per Albert.
- Còpia prèvia: `backup-20261223-reco-optin/`.

## Proves executades (mode prova, cap correu real)

- `pruebas_recomendaciones_optin.py`: **17/17** — només l'apuntada és
  candidata entre no preguntat / ha dit que no / opt-in sense
  consentiment / de baixa global / compte inactiva / sense correu;
  mode prova prepara sense enviar ni marcar; enviament injectat un
  sol cop, idempotent la mateixa setmana, llibre diferent la
  següent; baixa des de l'app atura el cicle; sense SMTP resum honest
  i setmana no marcada; programació dilluns 09:00 + recuperació.
- `pruebas_recomendaciones.py`: **42/42**.
- `pruebas_llengua_recomanacions.py`: **49/49** (amb Flask, rutes
  reals: 401 sense sessió, opt-out, aïllament entre usuaris).
- Paritat i18n ca/es/en i `node --check frontend/escritor.js`: nets.

## Límits honestos

- **SMTP real no provat aquí**: l'enviament usa la infraestructura
  existent de Novedades; si a producció l'SMTP no està configurat,
  el cicle ho diu i no marca setmanes com a enviades.
- Enllaços legals del catàleg: continua com estava (font com a tipus,
  sense URL inventades).
- Amb `--workers 1` el fil és correcte; amb més workers caldria
  cron extern (mateixa nota que Novedades). La idempotència per
  setmana protegeix igualment de duplicats.
