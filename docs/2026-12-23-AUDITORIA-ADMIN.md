# Auditoria forense ADMIN — LibraryDS (2026-12-23)

Treball **local** a `~/workspace/libraryds-audit/` (v4.3.0). **No desplegat.**
Producció no tocada. Cost 0 €: SMTP, router FreeLLMAPI i Stirling simulats
en les proves; cap enviament ni crida de pagament real.

## Mètode i credencials

- S'ha usat un **admin de prova local equivalent** (`admin_prova`) en un
  directori de dades aïllat temporal (`aislar_datos`), amb usuaris free/pro/
  invitat de prova. La credencial transitòria autoritzada **no s'ha escrit
  en cap fitxer, informe ni log** (usar-la via eina l'hauria deixada al log
  d'eines, contra l'ordre expressa); per això l'equivalent local etiquetat.
- Evidència executada: bateria nova `backend/pruebas_admin_forense.py`
  (**95/95**, exit 0), que enumera les **55 rutes `/api/admin/*`** del
  `url_map` i prova cada funció creant/editant/esborrant amb dades de prova.
- Abans de corregir: **64/95** (31 fallos reals reproduïts). Després: 95/95.
- Backup previ: `backup-20261223-admin/`.

## Permisos (provat, totes les rutes)

| Actor | Resultat en les 55 rutes admin |
|---|---|
| Anònim | 401 |
| Free | 403 |
| Pro | 403 |
| Invitat (free sense compte) | 403 |
| Admin | accés (cada funció provada a sota) |

CSRF: POST amb `Origin` aliè → 403. El botó admin només es mostra a admin,
però la barrera real és el backend (`_proteger`), provada ruta a ruta.

## Matriu funció × resultat

### Usuaris, rols, plans, moderació

| Funció | Abans | Després |
|---|---|---|
| Llistar usuaris (sense sal/hash) | ✔ | ✔ |
| Crear usuari | ✗ acceptava `x/y<script>`, correu invàlid i duplicat `VICTIMA` admin al costat de `victima` | ✔ mateixa validació que el canvi de nom, duplicat insensible a majúscules, correu validat/normalitzat, camp email afegit al panell |
| Canviar rol | ✗ pro sense caducitat (`pro_hasta=None`: pro permanent però «caducat» a `pro_estado`) | ✔ pro = 365 dies si no en queden; sessions revocades; error visible al panell |
| Bloquejar/activar | ✔ sessió i login morts | ✔ (també per id) |
| Últim admin | ✗ degradable via activar clau Pro i via aprovar sol·licitud Pro (lockout total) | ✔ protegit en totes les vies: rol, bloqueig, esborrat, clau Pro, sol·licitud |
| Fijar correu | ✔ (duplicat rebutjat) | ✔ |
| Reset contrasenya d'altri | ✗ **no revocava sessions** (sessió compromesa sobrevivia); sense UI | ✔ revoca sessions + evento; botó «Clau» a la taula (ca/es/en) |
| Esborrar usuari | ✗ deixava llibres/documents/baixes/vinculacions; **recrear el nom heretava tot** | ✔ purga Escriptor+documents+baixes+novetats+sol·licituds+avisos+vinculacions+recuperacions; recrear no hereta res (provat) |
| Renombrar compte | ✗ perdia llibres (identitat = nom) | ✔ migració de propietat (Escriptor, documents, baixes, novetats, sol·licituds, claus) |
| Claus Pro generar | ✔ | ✔ (amb candado) |
| Claus Pro revocar des del panell | ✗ **sempre 404**: el panell envia la clau emmascarada i el backend comparava l'exacta | ✔ resol per màscara única (409 si ambigua); la clau completa mai torna al navegador |
| Activar Pro (free) | ✔ però cremava la clau si la compte no existia; invitat → **500 i clau cremada**; admin → degradat a pro | ✔ invitat/admin rebutjats sense cremar; vigència se suma en renovar |
| Sol·licituds Pro llistar/aprovar/rebutjar | ✗ aprovar admin el degradava; compte esborrada quedava «aprovada» sense Pro | ✔ admin protegit; compte inexistent no es marca aprovada; renovació anticipada permesa |
| Trials/free | sense panell admin (estat per dispositiu/compte, no editable) | documentat com a limitació; estadístiques ampliades (sota) |
| Estadístiques (`/api/admin/estado`) | només usuaris/sessions/versió | ✔ + per rol, bloquejats, pro vigents, amb correu, sol·licituds pendents, baixes; línia d'estat del panell ho mostra |
| Eventos de seguretat | ✔ només lectura | ✔ + reset admin i revocació de clau registrats |

### OAuth (Google/Microsoft; Apple ajornat)

| Funció | Abans | Després |
|---|---|---|
| Guardar client id/secret | ✔ secret no viatja, buit conserva | ✔ |
| `valores` no-dict | ✗ 500 | ✔ 400 |
| Quitar proveïdor | ✔ | ✔ |

### Correu SMTP i correu a usuaris

| Funció | Abans | Després |
|---|---|---|
| Guardar SMTP | ✗ **guardar sense reescriure la contrasenya l'esborrava** i desactivava l'enviament | ✔ buida conserva (com OAuth); esborrat explícit amb `smtp_contrasena_borrar` |
| Port SMTP invàlid | ✗ es guardava `abc` i **totes les rutes de correu feien 500** | ✔ 400 en guardar; lector tolerant si el disc ja és corrupte |
| Secret SMTP al client | ✔ mai | ✔ |
| Correu de prova | ✔ honest | ✔ |
| Redacció (plantilles/usuaris/baixes) | punts de novetats amb interns 🔧 | ✔ només punts d'usuari |
| Prèvia | ✗ sense logo ni enllaç de baixa (no era la real); acceptava URLs del client; cometes sense escapar → `onclick` injectable; iframe sense sandbox | ✔ logo+baixa reals, URLs del servidor, escapament de cometes, `sandbox=""` |
| Enviar | ✗ destinatari repetit = correu duplicat; To+Bcc = **dos RCPT TO** | ✔ deduplicat; un sol RCPT (`to_addrs` explícit, Bcc conservat); límits assumpte/cos; desconeguts reportats |
| Baixa per token / omitits / reactivar | ✔ honest | ✔ comparació en temps constant; baixa segueix la compte en renombrar i mor en esborrar |
| Pendents (buzón local) | ✔ | ✔ |

### Correu automàtic de novetats

| Funció | Abans | Després |
|---|---|---|
| Config validar/guardar | ✔ | ✔ |
| Punts de la versió | ✗ v4.3.0 (paràgrafs plans) donava **0 punts**: «sense novetats», no enviava mai; i els 🔧 interns haurien sortit a free/pro | ✔ paràgrafs plans llegits; `solo_usuario=True` (🔧 fora) |
| Executar ara | ✗ **saltava el sòl anti-spam**: polsar repetit spamejava tothom | ✔ respecta sòl d'1 dia i no reenvia la mateixa versió |
| Destinataris | fail-open si baixes il·legibles | ✔ fail-closed |
| Mode versions / catch-up dies | envia en creuar el llindar / en tornar el servidor | semàntica original de la bateria existent; es respecta i es documenta |

### Novetats editables

| Funció | Abans | Després |
|---|---|---|
| Crear/editar (fusiona idiomes)/borrar | ✔ | ✔ amb candado (carreres perdien notes) |
| `max_vistas`/`textos` invàlids | ✗ 500; punts com a string s'iteraven lletra a lletra | ✔ 400 / validació de tipus i límits |
| Audiència admin / `puntos_admin` | ✔ no filtren a free (provat) | ✔ |
| Duració | ✔ clampa 1–120, invàlida 400 | ✔ |

### IA: control, Groq, FreeLLMAPI, Stirling

| Funció | Abans | Després |
|---|---|---|
| IA en temps real / estat | ✔ però XSS: URL/cadena/model/text/error del router sense escapar a `innerHTML` | ✔ escapats |
| Control: cadena, interruptors, model | ✔ | ✔ |
| URL FreeLLMAPI | ✗ validació per subcadena: `127.0.0.1.evil.cat`, `evil.cat/127.0.0.1`, `localhost.evil.cat` passaven → **credencials del router i claus de proveïdor a un host aliè** | ✔ host exacte loopback (`127.0.0.1`/`localhost`/`::1`), sense credencials a la URL; també en llegir la config |
| Assignació per funció | acceptava funcions arbitràries | ✔ només `FUNCIONES_IA` |
| Catàleg / claus IA llistar-afegir-editar-quitar | ✔ (router simulat) | ✔ id enter obligatori (traversal rebutjat); proveïdors amb llista blanca de camps (cap secret del router arriba al panell) |
| Models llista/alta/editar/provar/baixa, sincronitzar | ✔ backend; alta/baixa sense UI | ✔ provat; UI absent documentada |
| Provar xat / provar tots | ✗ concurrència `abc` → 500, sense cap | ✔ 400 / cap 5 |
| Credencials router | ✔ 0600, no retornen | ✔ (sense UI) |
| Groq guardar/borrar | ✔ clau no viatja; input HTML mal format | ✔ input corregit |
| Stirling guardar/provar/fusionar | ✗ acceptava `file:///etc/passwd` en guardar | ✔ esquema/host validats en guardar (400); provar honest; fusionar ≥2 PDF (simulat) |

### Sessions, aïllament i dades

| Prova | Resultat |
|---|---|
| Altre usuari llegeix document aliè | 404 ✔ |
| **Admin llegeix document aliè** | 404 ✔ (sense accés global, per disseny) |
| Descarregar arxiu aliè | 404 ✔ |
| Arxiu sense propietari conegut | ✗ abans es servia a qualsevol sessió → ✔ ara fail-closed (documents d'Escriptor es resolen pel seu registre) |
| Sessió de compte esborrada | morta ✔; si el fitxer de comptes és llegible i la compte no hi és, la sessió mor (abans conservava el rol guardat, inclòs admin) |
| Login: enumeració per timing | ✔ PBKDF2 també si la compte no existeix; comparació en temps constant |
| Recuperació compte OAuth-only | ✗ 500 (`enviado` sense assignar) → ✔ 200 amb missatge genèric |
| Permisos de fitxers | `.texto.json` i registre de propietaris ara 0600 amb candado |

### Frontend admin

- Listener duplicat de canvi de rol (dos POST per canvi) → un, amb error visible.
- Inputs Groq i contrasenya SMTP mal formats (atributs trencats) → corregits.
- Crear usuari: camp email afegit. Reset de contrasenya: botó nou.
- XSS panell IA corregit (sota). Iframe de prèvia amb `sandbox=""`.
- Idioma/pestanyes/Groq local de «guardar configuració» són **locals de
  l'admin** (localStorage), no política global del servidor; només Stirling
  es guarda al servidor. Documentat, no canviat.

## Proves executades

| Bateria | Resultat |
|---|---|
| `pruebas_admin_forense.py` (nova) | **95/95** |
| `pruebas_correo_envio.py` | 161/161 (fakes actualitzats a `to_addrs`) |
| `pruebas_correo_auto.py` | 59/59 |
| `pruebas_novedades.py` | 130/130 |
| `pruebas_auth_oauth.py` | 206/206 (cal `cryptography` al venv) |
| `pruebas_aislamiento.py` | 50/50 |
| `pruebas_aislamiento_datos.py` | 10/10 |
| `pruebas_free_trial.py` | 36/36 |
| `pruebas_escritor.py` | 66/66 |
| `node --check` auth.js/script.js | ✔ |

No executables en aquest entorn (preexistent, no d'aquesta auditoria):
`pruebas_admin_ia.py` importa `clave_nvidia`, mòdul absent en aquesta còpia;
`pruebas_regresion.py` necessita pyspellchecker; `pruebas_i18n.py` falla en
3 fitxers de marca absents. La gestió IA es va provar amb router simulat a
la bateria forense.

## Fitxers tocats

`backend/app.py`, `backend/auth.py`, `backend/escritor.py`,
`backend/correo_envio.py`, `backend/correo_novedades_auto.py`,
`backend/novedades.py`, `backend/flm_admin.py`, `backend/stirling.py`,
`backend/pruebas_admin_forense.py` (nova), `backend/pruebas_correo_envio.py`
(fakes), `frontend/auth.js`, `frontend/script.js` (escapaments IA),
`frontend/index.html` (sandbox), `frontend/idiomas/{ca,es,en}.json`
(3 claus noves). Nota: altres treballs concurrents (semàfor visual) també
han tocat `script.js`/`index.html` en el mateix arbre; no són d'aquesta
auditoria.

## Limitacions i pendents (honestos)

- **Sense UI** (backend provat): alta/baixa de models IA, editar clau IA,
  credencials del router, fusionar PDF Stirling. Apple OAuth ajornat.
- **Trials/plans**: no hi ha panell per veure/editar trials per dispositiu
  ni `pro_hasta` manual; rol pro = 365 dies per totes les vies.
- **Tokens de sessió i de baixa en clar** als JSON (0600). Passar a hash
  és canvi amb compatibilitat (invalidaria sessions); no fet, risc documentat.
- **Identitat per nom** als magatzems: mitigat amb migració en renombrar i
  purga en esborrar; la solució estructural seria `usuario_id` a tot arreu.
- Bloqueig de login per usuari (10/120 s, en memòria): permet bloquejar una
  compte aliena 2 minuts; sense límit per IP. Documentat, no canviat.
- Baixa/alta per GET: un escàner de correu amb prefetch podria donar de
  baixa; el POST one-click existeix per a la baixa.
- Res verificat en navegador real ni en producció: evidència local amb
  `test_client` i simulacions. Pendent la comprovació d'Albert en local.
