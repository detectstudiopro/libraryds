# Pagaments LibraryDS — Pro 15 €/any (27/12/2026, v4.5.7)

Decisió d'Albert (27/12/2026): LibraryDS Pro **15 € / 365 dies**, com
SoundDS i SkateDS. Pagaments amb targeta/PayPal a totes les apps DS;
a l'app només hi diu «Pagar» (ca/es) / «Pay» (en), i a la pàgina de
pagament es tria targeta, PayPal, etc. LibraryDS és prova gratuïta
de 7 dies, mai «gratis 100%».

## Producte creat (compte DETECTSTUDIO, live, ningú cobrat per provar)
- Producte `prod_Vt7OLAKnbP7TtB` «LibraryDS Pro» (365 dies).
- Preu `price_1UrL9WLe7pUxZcizfENbNFBS`: 1500 cèntims EUR, pagament únic.
- Payment Link `plink_1UrL9YLe7pUxZcizb2dYe1JF`: https://buy.stripe.com/28EdRa80O3k0aax7xta3u0c
  Mètodes dinàmics del compte (targeta + PayPal activats i verificats
  per API; `payment_method_types` sense restringir). Tornada a
  `https://libraryds.duckdns.org/?pago=ok`.
- IVA/Stripe Tax no configurat (mateix criteri que les altres apps);
  revisió fiscal/termes/reemborsaments pendent abans de vendre en serio.

## Codi (4.5.7)
- `backend/app.py`: `PAYMENT_LINK_PRO` amb el link i `_pago_pro(reg)`;
  les respostes de sessió porten `pago: {payment_link, referencia, email}`.
- `frontend/auth.js`: al modal de sol·licitud Pro, enllaç «Pagar»/«Pay»
  (`pro_pagar` ca/es/en, paritat 1640/1640/1640) només si el link és
  `https://`, amb `client_reference_id` i `prefilled_email`.
- Clau `pro_pagar` afegida també a
  `despliegue/generar_diccionarios_i18n.py`.

## Activació
Manual en rebre l'avís de pagament (com SoundDS/SkateDS) fins que el
webhook acrediti automàticament: en `checkout.session.completed` amb
`client_reference_id` = email/usuari, passar el compte a Pro +365 dies,
idempotent per id de sessió.

## Pendents
Webhook automàtic, revisió legal/fiscal, veredicte iPhone d'Albert
(botó Pagar ca/es/en). Desplegament: GitHub primer (un push), després
`despliegue/desplegar-vps.sh` fitxer a fitxer amb còpia prèvia.
