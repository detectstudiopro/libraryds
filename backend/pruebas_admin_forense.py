#!/usr/bin/env python3
"""Auditoria forense ADMIN (2026-12-23): permisos de les 55 rutes
/api/admin/*, usuaris/rols/plans, claus Pro, sol·licituds, OAuth, SMTP,
correu manual i automàtic, novetats, IA/FreeLLMAPI (router simulat),
Groq, Stirling (simulat), estadístiques/eventos, aïllament entre
usuaris, sessions, herència en esborrar/recrear i renombrar, últim
admin, CSRF i recuperació OAuth-only.

Dades aïllades (aislar_datos), admin de prova local equivalent, cap
credencial real, cap enviament real (SMTP/router/Stirling simulats).

Uso: python3 backend/pruebas_admin_forense.py
"""
import os, sys, tempfile, json, time, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aislar_datos
aislar_datos.aislar("lds_admin_forense_")
os.environ["LDS_SIN_HILOS"]="1"
for k in ("GROQ_API_KEY",): os.environ.pop(k,None)
import auth, app as A
PW="ProvaAdmin#2026"
res=[]
def chk(n,c,d=""):
    res.append((n,bool(c),str(d)[:220])); print(("OK " if c else "FALLO ")+n+(" | "+str(d)[:220] if d else ""))
def cli(u=None,p=PW):
    c=A.app.test_client()
    if u:
        r=c.post("/api/auth/login",json={"usuario":u,"contrasena":p}); assert r.status_code==200,(u,r.status_code,r.get_json())
    return c
auth.crear_usuario("admin_prova",PW,"admin","admin@prova.cat")
auth.crear_usuario("free_prova",PW,"free","free@prova.cat")
auth.crear_usuario("pro_prova",PW,"pro","pro@prova.cat")
ca,cf,cp,c0=cli("admin_prova"),cli("free_prova"),cli("pro_prova"),cli()
ci=cli(); ci.post("/api/auth/invitado",json={"dispositivo":"disp-forense-1"})
# permisos totes rutes admin
rutes=[]
for r in A.app.url_map.iter_rules():
    if r.rule.startswith("/api/admin/"):
        for m in sorted(r.methods-{"HEAD","OPTIONS"}):
            url=r.rule.replace("<usuario>","free_prova").replace("<int:mid>","1").replace("<int:id_clave>","1").replace("<id_clave>","1")
            rutes.append((m,url))
print("RUTES ADMIN",len(rutes))
bad=[]
for m,u in rutes:
    codes=[getattr(c,m.lower())(u,json={}).status_code for c in (c0,cf,cp,ci)]
    if codes!=[401,403,403,403]: bad.append((m,u,codes))
chk("permisos totes rutes admin anon401 free/pro/inv403",not bad,bad[:5])
# usuaris CRUD
r=ca.post("/api/admin/usuarios",json={"usuario":"victima","contrasena":PW,"rol":"free","email":"victima@prova.cat"}); chk("crear usuari",r.status_code==200,r.get_json())
r=ca.post("/api/admin/usuarios",json={"usuario":"VICTIMA","contrasena":PW,"rol":"admin","email":"altra@prova.cat"}); chk("duplicat majuscules rebutjat",r.status_code==400,r.get_json())
r=ca.post("/api/admin/usuarios",json={"usuario":"x/y<script>","contrasena":PW,"rol":"free","email":"no-es-correu"}); chk("nom/correu invalids rebutjats",r.status_code==400,r.get_json())
cv=cli("victima")
r=ca.post("/api/admin/usuarios/victima/contrasena",json={"contrasena":"NovaClau#2026"}); chk("reset admin",r.status_code==200,r.get_json())
chk("reset admin revoca sessions antigues",cv.get("/api/auth/session").get_json().get("autenticado")==False,cv.get("/api/auth/session").get_json())
cv=cli("victima","NovaClau#2026")
# rol pro expiry / admin demote via pro
r=ca.post("/api/admin/usuarios/victima/rol",json={"rol":"pro"}); u=auth.usuario_por_nombre("victima"); chk("rol pro amb caducitat",u.get("pro_hasta") and u["pro_hasta"]>time.time(),u.get("pro_hasta"))
ca.post("/api/admin/usuarios/victima/rol",json={"rol":"free"})
# claus
r=ca.post("/api/admin/claves",json={"n":3}); claus=r.get_json()["claves"]; chk("generar 3 claus",len(claus)==3)
llista=ca.get("/api/admin/claves").get_json()["claves"]; masc=[x["clave"] for x in llista if x["activa"]]
r=ca.post("/api/admin/claves/revocar",json={"clave":masc[0]}); chk("revocar com fa el panell (emmascarada)",r.status_code==200,(r.status_code,r.get_json(),masc[0]))
# activar invitat/admin no crema ni degrada
r=ci.post("/api/auth/activar-pro",json={"clave":claus[1]}); chk("invitat no activa pro",r.status_code in (400,403),(r.status_code,r.get_json()))
r=ca.post("/api/auth/activar-pro",json={"clave":claus[2]}); chk("admin no es degrada activant pro",auth.usuario_por_nombre("admin_prova")["rol"]=="admin" and r.status_code in (400,403),(r.status_code,auth.usuario_por_nombre("admin_prova")["rol"]))
d=auth._leer_json("usuarios.json",{"usuarios":[]})
for u in d["usuarios"]:
    if u["usuario"]=="admin_prova": u["rol"]="admin"; u["pro_hasta"]=None
auth._guardar_json("usuarios.json",d)
ca=cli("admin_prova")
cv=cli("victima","NovaClau#2026")
clau_v=ca.post("/api/admin/claves",json={"n":1}).get_json()["claves"][0]
r=cv.post("/api/auth/activar-pro",json={"clave":clau_v}); chk("free activa pro",r.status_code==200 and auth.usuario_por_nombre("victima")["rol"]=="pro",r.get_json())
r=cf.post("/api/auth/activar-pro",json={"clave":clau_v}); chk("clau reutilitzada rebutjada",r.status_code==400,r.get_json())
# sol pro admin
auth.crear_usuario("solicitant",PW,"free","sol@prova.cat"); cs=cli("solicitant"); cs.post("/api/auth/pro/solicitar",json={})
r=ca.get("/api/admin/pro/solicitudes"); chk("llistar sol pro",any(s["usuario"]=="solicitant" for s in r.get_json()["solicitudes"]))
r=ca.post("/api/admin/pro/resolver",json={"usuario":"solicitant","aprobar":True}); chk("aprovar pro 365",r.status_code==200 and auth.pro_estado("solicitant")["pro"],r.get_json())
ca.post("/api/auth/pro/solicitar",json={}); r=ca.post("/api/admin/pro/resolver",json={"usuario":"admin_prova","aprobar":True})
chk("aprovar sol admin no degrada",auth.usuario_por_nombre("admin_prova")["rol"]=="admin",auth.usuario_por_nombre("admin_prova")["rol"])
d=auth._leer_json("usuarios.json",{"usuarios":[]})
for u in d["usuarios"]:
    if u["usuario"]=="admin_prova": u["rol"]="admin"; u["pro_hasta"]=None
auth._guardar_json("usuarios.json",d)
ca=cli("admin_prova")
# oauth
r=ca.post("/api/admin/oauth",json={"proveedor":"google","valores":{"google_client_id":"cid-prova","google_client_secret":"secret-prova-123"}}); chk("oauth guardar",r.status_code==200,r.get_json())
r=ca.get("/api/admin/oauth"); chk("oauth secret no viatja", "secret-prova-123" not in r.get_data(as_text=True),r.get_json())
ca.post("/api/admin/oauth",json={"proveedor":"google","valores":{"google_client_id":"cid2","google_client_secret":""}})
cfg=auth._leer_json("config_ia.json",{}); chk("oauth secret buit conserva",cfg.get("google_client_secret")=="secret-prova-123",cfg.get("google_client_id"))
r=ca.post("/api/admin/oauth",json={"proveedor":"google","valores":"basura"}); chk("oauth valores no dict no 500",r.status_code==400,r.status_code)
ca.post("/api/admin/oauth",json={"proveedor":"google","valores":{}}); chk("oauth quitar",not auth._leer_json("config_ia.json",{}).get("google_client_id"))
# smtp preservar + puerto
ca.post("/api/admin/correo",json={"smtp_host":"smtp.prova.cat","smtp_puerto":"587","smtp_usuario":"a@prova.cat","smtp_contrasena":"smtp-secret-prova","smtp_desde":"a@prova.cat","smtp_starttls":True,"smtp_activo":True})
r=ca.get("/api/admin/correo"); chk("smtp secret no viatja","smtp-secret-prova" not in r.get_data(as_text=True),r.get_json())
ca.post("/api/admin/correo",json={"smtp_host":"smtp.prova.cat","smtp_puerto":"587","smtp_usuario":"a@prova.cat","smtp_contrasena":"","smtp_desde":"a@prova.cat","smtp_starttls":True,"smtp_activo":True})
cfg=auth._leer_json("config_ia.json",{}); chk("smtp guardar sense reescriure clau la conserva",cfg.get("smtp_contrasena")=="smtp-secret-prova" and cfg.get("smtp_activo"),(cfg.get("smtp_activo"),bool(cfg.get("smtp_contrasena"))))
r=ca.post("/api/admin/correo",json={"smtp_host":"smtp.prova.cat","smtp_puerto":"abc","smtp_usuario":"a@prova.cat","smtp_contrasena":"x","smtp_desde":"a@prova.cat","smtp_activo":True})
r2=ca.get("/api/admin/correo"); chk("smtp puerto invalid no trenca (400 i GET ok)",r.status_code==400 and r2.status_code==200,(r.status_code,r2.status_code))
# correu enviar fake
import correo_envio
enviats=[]
class FakeSMTP:
    def send_message(self,m,**kw): enviats.append(m)
    def quit(self): pass
correo_envio._conectar=lambda cfg: FakeSMTP()
# assegurar smtp actiu valid
ca.post("/api/admin/correo",json={"smtp_host":"smtp.prova.cat","smtp_puerto":"587","smtp_usuario":"a@prova.cat","smtp_contrasena":"smtp-secret-prova","smtp_desde":"a@prova.cat","smtp_starttls":True,"smtp_activo":True})
r=ca.post("/api/admin/correo/enviar",json={"destinatarios":["free_prova","free_prova","solicitant"],"asunto":"Prova","cuerpo":"Hola {usuario}","idioma":"ca"})
chk("correu enviar fake",r.status_code==200 and r.get_json().get("enviados")==2,(r.status_code,r.get_json(),len(enviats)))
if enviats: chk("correu To/Bcc destinatari unic RCPT",enviats[0]["To"]=="free@prova.cat" and enviats[0]["Bcc"]=="free@prova.cat",(enviats[0]["To"],enviats[0]["Bcc"]))
r=ca.post("/api/admin/correo/previa",json={"destinatarios":["free_prova"],"asunto":"x","cuerpo":"hola","idioma":"es","enlace_baja":'https://x/" onclick="alert(1)',"logo_url":'https://x/" onerror="alert(1)'})
chk("previa escapa cometes atribut", 'onclick="alert' not in r.get_data(as_text=True) and 'onerror="alert' not in r.get_data(as_text=True),r.status_code)
# baja/reactivar
tok=correo_envio.token_de("free_prova"); r=c0.get(f"/api/correo/baja/{tok}?i=ca"); chk("baja token",correo_envio.esta_en_baja("free_prova"))
r=ca.post("/api/admin/correo/enviar",json={"destinatarios":["free_prova"],"asunto":"Prova","cuerpo":"Hola","idioma":"ca"}); chk("baja omitit honest",r.status_code==400 or r.get_json().get("omitidos"),r.get_json())
r=ca.post("/api/admin/correo/reactivar",json={"usuario":"free_prova"}); chk("reactivar admin",r.status_code==200 and not correo_envio.esta_en_baja("free_prova"))
# auto anti-spam + punts interns
import correo_novedades_auto as cna
punts=cna._puntos_actuales("es"); chk("auto sense punts interns 🔧",not any(p.strip().startswith("🔧") for p in punts),punts[:2])
ca.post("/api/admin/correo/automatico",json={"activo":True,"hora":9,"minuto":0,"modo":"dias","cada":7,"idioma":"es","base":"https://libraryds.duckdns.org"})
r=ca.post("/api/admin/correo/automatico/ejecutar",json={}); n1=len(enviats)
r2=ca.post("/api/admin/correo/automatico/ejecutar",json={}); chk("auto executar respecta sol 1 dia",r2.status_code==400 and len(enviats)==n1,(r.status_code,r2.status_code,r2.get_json()))
r=ca.post("/api/admin/correo/automatico",json={"activo":True,"hora":99,"minuto":0,"modo":"x","cada":7,"idioma":"xx","base":"javascript:alert(1)"}); chk("auto config invalida 400",r.status_code==400,r.get_json())
# novetats
r=ca.post("/api/admin/novedades",json={"textos":{"es":{"titulo":"Nota prova","puntos":["punt"],"puntos_admin":["secret admin"]}},"version":"9.9.9","activa":True,"audiencia":"todos","max_vistas":1})
nid=(r.get_json().get("nota") or {}).get("id"); chk("novetat crear",r.status_code==200 and nid,r.get_json())
r=cf.get("/api/novedades"); chk("novetat punts_admin no filtren a free","secret admin" not in r.get_data(as_text=True),r.get_json())
r=ca.post("/api/admin/novedades",json={"textos":{"es":{"titulo":"x","puntos":["y"]}},"max_vistas":"abc"}); chk("novetat max_vistas invalid no 500",r.status_code==400,r.status_code)
r=ca.post("/api/admin/novedades",json={"textos":"basura"}); chk("novetat textos invalid no 500",r.status_code==400,r.status_code)
r=ca.post("/api/admin/novedades",json={"duracion":"abc"}); chk("duracio invalida 400",r.status_code==400,r.status_code)
if nid:
    r=ca.post("/api/admin/novedades",json={"id":nid,"textos":{"ca":{"titulo":"Nota prova ca","puntos":["punt ca"]}},"version":"9.9.9","activa":True,"audiencia":"admin","max_vistas":2}); chk("novetat editar fusiona",r.status_code==200,r.get_json())
    r=cf.get("/api/novedades"); chk("novetat audiencia admin oculta free","Nota prova" not in r.get_data(as_text=True))
    r=ca.post("/api/admin/novedades/borrar",json={"id":nid}); chk("novetat borrar",r.status_code==200)
# IA control SSRF
for url in ["http://127.0.0.1.evil.cat","http://evil.cat/127.0.0.1","http://localhost.evil.cat","https://libraryds.evil.cat"]:
    r=ca.post("/api/admin/ia/control",json={"freellmapi_url":url}); chk(f"flm url rebutjada {url}",r.status_code==400,r.status_code)
r=ca.post("/api/admin/ia/control",json={"groq_activo":False,"flm_activo":True,"flm_modelo":"model-prova","ia_cadena":["groq","local","basura","groq"],"asignar":{"funcion":"consultas","modelo":"plat/model"}})
chk("ia control guardar",r.status_code==200 and r.get_json()["control"]["orden"]==["groq","local"],r.get_json())
r=ca.post("/api/admin/ia/probar-modelos",json={"concurrencia":"abc"}); chk("probar-modelos concurrencia invalida no 500",r.status_code==400,r.status_code)
r=ca.post("/api/admin/ia/probar-modelos",json={"concurrencia":9999}); chk("probar-modelos concurrencia cap",r.status_code in (400,502),r.status_code)
# fake FLM
import flm_admin
auth._guardar_json("freellmapi_admin.json",{"email":"router@prova.cat","password":"RouterProva#2026"})
# credenciales via ruta
r=ca.post("/api/admin/ia/credenciales",json={"email":"router@prova.cat","password":"RouterProva#2026"}); chk("ia credenciales guardar sense retorn clau",r.status_code==200 and "RouterProva" not in r.get_data(as_text=True),r.get_json())
calls=[]
def fake_peticion(ruta,datos=None,token=None,metodo=None,timeout=20):
    calls.append((metodo or ("POST" if datos is not None else "GET"),ruta,datos))
    if ruta=="/api/ping": return 200,{"status":"ok"},1
    if ruta=="/api/auth/login": return 200,{"token":"tok-fake"},1
    if ruta=="/api/models" and datos is None: return 200,[{"id":1,"platform":"plat","modelId":"m1","enabled":True,"supportsVision":True}],1
    if ruta=="/api/models": return 201,{"id":2},1
    if ruta.startswith("/api/models/") and ruta.endswith("/test"): return 200,{"success":True},1
    if ruta.startswith("/api/models/"): return 200,{},1
    if ruta=="/api/models/sync": return 200,{},1
    if ruta=="/api/keys" and datos is None: return 200,[{"id":7,"platform":"plat","maskedKey":"sk-…1234","status":"healthy","enabled":True}],1
    if ruta=="/api/keys": return 201,{"maskedKey":"sk-…9999"},1
    if ruta.startswith("/api/keys/"): return 200,{},1
    if ruta=="/api/keys/providers": return 200,{"providers":[{"platform":"plat","name":"Plat","configured":True,"keyCount":1}],"summary":{}},1
    if ruta=="/v1/chat/completions": return 200,{"choices":[{"message":{"content":"ok"}}]},1
    return 404,{"error":"no"},1
flm_admin.peticion=fake_peticion
# token unificat fake
open(os.path.join(os.environ["LDS_DATOS"],"freellmapi.token"),"w").write("freellmapi-fake")
for nom,met,url,body in [
 ("ia estat","get","/api/admin/ia/estado",None),("ia catalogo","get","/api/admin/ia/catalogo",None),
 ("ia claus llista","get","/api/admin/ia/claves",None),("ia proveidors","get","/api/admin/ia/proveedores",None),
 ("ia models llista","get","/api/admin/ia/modelos",None),("ia model alta","post","/api/admin/ia/modelos",{"platform":"plat","modelId":"m2"}),
 ("ia model editar","patch","/api/admin/ia/modelos/1",{"enabled":False}),("ia model probar","post","/api/admin/ia/modelos/1/probar",{}),
 ("ia sincronitzar","post","/api/admin/ia/sincronizar",{}),("ia clau afegir","post","/api/admin/ia/claves",{"plataforma":"personalizada","proveedor":"plat","clave":"sk-prova-123456"}),
 ("ia clau editar","patch","/api/admin/ia/claves/7",{"enabled":False}),("ia probar xat","post","/api/admin/ia/probar",{}),
 ("ia probar tots","post","/api/admin/ia/probar-modelos",{"concurrencia":2}),
 ("ia model baixa","delete","/api/admin/ia/modelos/1",None),("ia clau quitar","delete","/api/admin/ia/claves/7",None)]:
    r=getattr(ca,met)(url,json=body) if body is not None else getattr(ca,met)(url)
    chk(nom,r.status_code in (200,201), (r.status_code,r.get_json()))
r=ca.delete("/api/admin/ia/claves/..%2Fmodels%2F1"); chk("ia clau id traversal rebutjat",r.status_code in (400,404,405), (r.status_code,calls[-1] if calls else None))
# groq
r=ca.post("/api/admin/ia/groq/clave",json={"clave":"gsk-prova"}); chk("groq guardar",r.get_json().get("activo")==True)
r=ca.get("/api/admin/ia"); chk("groq clau no viatja","gsk-prova" not in r.get_data(as_text=True))
ca.post("/api/admin/ia/groq/clave",json={"clave":""}); chk("groq borrar",ca.get("/api/admin/ia").get_json()["proveedores"]["groq"]["activo"]==False)
# stirling
r=ca.post("/api/admin/stirling",json={"url":"file:///etc/passwd","activo":True}); chk("stirling url invalida rebutjada",r.status_code==400,r.status_code)
r=ca.post("/api/admin/stirling",json={"url":"http://127.0.0.1:9","activo":True}); chk("stirling guardar",r.status_code==200)
r=ca.post("/api/admin/stirling/probar",json={}); chk("stirling probar honest",r.status_code==200 and r.get_json()["conexion"]["ok"]==False,r.get_json())
r=ca.post("/api/admin/stirling/fusionar",data={"fileInput":(io.BytesIO(b"%PDF-1"),"a.pdf")},content_type="multipart/form-data"); chk("stirling fusionar <2 rebutja",r.status_code==400,r.status_code)
import stirling
stirling.fusionar_pdfs=lambda rutas,salida: open(salida,"wb").write(b"%PDF-fusionat")
r=ca.post("/api/admin/stirling/fusionar",data={"fileInput":[(io.BytesIO(b"%PDF-1"),"a.pdf"),(io.BytesIO(b"%PDF-2"),"b.pdf")]},content_type="multipart/form-data")
chk("stirling fusionar fake",r.status_code==200 and r.data.startswith(b"%PDF-fusionat"),r.status_code)
ca.post("/api/admin/stirling",json={"url":"","activo":False})
# estat / esdeveniments / pendents
r=ca.get("/api/admin/estado"); chk("admin estat",r.status_code==200 and r.get_json()["usuarios"]>=5,r.get_json())
r=ca.get("/api/admin/eventos"); chk("admin esdeveniments",r.status_code==200 and len(r.get_json()["eventos"])>0)
r=ca.get("/api/admin/correos-pendientes"); chk("admin pendents",r.status_code==200)
r=ca.get("/api/admin/correo/redaccion"); chk("redaccio sense secret smtp","smtp-secret-prova" not in r.get_data(as_text=True))
# aillament: llibre + document, esborrar i recrear mateix nom
auth.crear_usuario("hereta",PW,"free","hereta@prova.cat"); ch=cli("hereta")
r=ch.post("/api/escritor/libros",json={"titulo":"Llibre secret hereta"}); chk("crear llibre",r.status_code in (200,201),r.get_json())
r=ch.post("/api/documents/upload",data={"file":(io.BytesIO("text secret hereta".encode()),"secret.txt")},content_type="multipart/form-data")
docid=r.get_json().get("id"); arxiu=r.get_json().get("archivo"); chk("pujar document",bool(docid),r.get_json())
chk("altre usuari no llegeix doc",cf.get(f"/api/documents/{docid}/text").status_code==404)
chk("admin no llegeix doc aliè",ca.get(f"/api/documents/{docid}/text").status_code==404)
chk("altre no descarrega arxiu",cf.get(f"/archivos/{arxiu}").status_code==404)
# arxiu orfe
open(os.path.join(A.app.config["UPLOAD_FOLDER"],"orfe-secret.txt"),"w").write("orfe")
chk("arxiu sense propietari no es serveix a qualsevol",cf.get("/archivos/orfe-secret.txt").status_code==404,cf.get("/archivos/orfe-secret.txt").status_code)
r=ca.delete("/api/admin/usuarios/hereta"); chk("admin esborra usuari",r.status_code==200,r.get_json())
chk("sessio esborrat morta",ch.get("/api/auth/session").get_json().get("autenticado")==False)
ca.post("/api/admin/usuarios",json={"usuario":"hereta","contrasena":PW,"rol":"free","email":"hereta2@prova.cat"})
ch2=cli("hereta"); r=ch2.get("/api/escritor/estado"); chk("recrear mateix nom NO hereta llibres","Llibre secret hereta" not in r.get_data(as_text=True),r.status_code)
chk("recrear mateix nom NO hereta doc",ch2.get(f"/api/documents/{docid}/text").status_code==404)
# renombrar conserva dades propies
auth.crear_usuario("renombra",PW,"free","ren@prova.cat"); cr=cli("renombra"); cr.post("/api/escritor/libros",json={"titulo":"Llibre renombra"})
r=cr.post("/api/auth/nombre",json={"nombre":"renombrat"}); chk("renombrar",r.status_code==200,r.get_json())
r=cr.get("/api/escritor/estado"); chk("renombrar conserva llibres","Llibre renombra" in r.get_data(as_text=True))
# ultim admin / auto-bloqueig
r=ca.post("/api/admin/usuarios/admin_prova/rol",json={"rol":"free"}); chk("ultim admin no degradable",r.status_code==400,r.get_json())
r=ca.delete("/api/admin/usuarios/admin_prova"); chk("admin no s'esborra",r.status_code==400)
r=ca.post("/api/admin/usuarios/admin_prova/estado",json={"estado":"bloqueado"}); chk("admin no es bloqueja",r.status_code==400)
# bloqueig revoca
auth.crear_usuario("bloquejable",PW,"free","bl@prova.cat"); cb=cli("bloquejable")
ca.post("/api/admin/usuarios/bloquejable/estado",json={"estado":"bloqueado"})
chk("bloqueig mata sessio i login",cb.get("/api/auth/session").get_json().get("autenticado")==False and cli.__class__ and A.app.test_client().post("/api/auth/login",json={"usuario":"bloquejable","contrasena":PW}).status_code==401)
ca.post("/api/admin/usuarios/bloquejable/estado",json={"estado":"activo"})
# CSRF origen
r=ca.post("/api/admin/usuarios",json={"usuario":"csrf","contrasena":PW,"rol":"admin"},headers={"Origin":"https://evil.cat"}); chk("CSRF origen aliè 403",r.status_code==403,r.status_code)
# recuperacio compte oauth sense contrasenya no 500
auth.crear_usuario_externo("oauth@prova.cat","google","sub-prova-1",nombre="Oauth Prova")
r=c0.post("/api/auth/recuperar/solicitar",json={"email":"oauth@prova.cat"}); chk("recuperar oauth-only no 500",r.status_code==200,(r.status_code,r.get_data(as_text=True)[:150]))
print("\nTOTAL",sum(1 for _,c,_ in res if c),"/",len(res),"fallos",[n for n,c,_ in res if not c])

sys.exit(1 if any(not c for _,c,_ in res) else 0)
