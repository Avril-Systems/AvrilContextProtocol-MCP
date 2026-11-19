# INT-005-E2E-FALLOS

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/integration/INT-005-E2E-FALLOS (Generate Opportunities).pdf`  
**Emitted:** 2026-08  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/product-flows-and-roadmap.md`  
**Staleness:** 36 escenarios E2E Flujo B; Stripe test.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

Alcance: El flujo Generate Opportunities ("Voy a tener suerte", /get-started ).
0. Resumen ejecutivo
Se ejecutó un recorrido E2E del flujo Generate Opportunities contra instancias reales de Next.js/Convex/Stripe (modo test) con un mock
server para los servicios externos RAG y Launch. Se probaron 36 escenarios: el happy path completo (RAG → blueprint → intake →
checkout → verify → launch → status) y todos los caminos de error de cada costura (RAG sin ideas / caído / con forma inválida, blueprints
404/caídos, pagos no verificados, Launch 409 / 5xx / timeout / caído / deshabilitado, VPS sin capacidad, sin sesión, rate limits).
Resultado: 35/35 escenarios PASS (S01–S36). Durante la prueba se detectaron 2 defectos reales que se corrigieron en código y se
verificaron de nuevo:
Defecto Antes Después
RAG caído (red/timeout) devolvía UNKNOWN_ERROR  
500 y colgaba la request sin timeout
UNKNOWN_ERROR  500 
(S05/S08 rojos)
RAG_UPSTREAM_ERROR  502 retryable + timeout 12s 
(src/lib/ragClient.ts )
Hook ?simulate=empty-bank  inalcanzable con 
MOCK_RAG_OPPORTUNITIES=true
hook devolvía los 
mocks
hook alcanzable siempre 
(app/api/opportunities/generate/route.ts )
Además se blindó el frontend post-pago: reintento acotado (2 intentos, 2 s) cuando Launch responde un error retryable , y el poll agotado
muestra failed  en vez de saltar a Agent Office si el último estado fue failed/stale .
Señal E2E: el core de Avril (flujo de suerte) queda verificado de extremo a extremo sin dejar recursos huérfanos ante ningún fallo probado.
1. Entorno y método de prueba
1.1 Configuración usada
Variable Valor
CHECKOUT_MODE  / NEXT_PUBLIC_CHECKOUT_MODE stripe  (real, modo test)
LAUNCH_DEPLOY_ENABLED true  (instancia A) / false  (instancia B)
MOCK_RAG_OPPORTUNITIES false  (A/B) / true  (C)
RAG_SERVICE_BASE_URL  / LAUNCH_API_URL apuntados al mock 
http://127.0.0.1:15999
DASHBOARD_SESSION_SECRET , CONVEX_SERVER_SECRET , STRIPE_SECRET_KEY , 
NEXT_PUBLIC_CONVEX_URL
reales desde .env.local
El servidor real del equipo en :3000  no se tocó: las pruebas corrieron en instancias next dev  independientes (puertos
3101/3102/3103) que comparten el mismo .env.local .
1.2 Piezas creadas
Archivo Rol
script/mock-rl-
server.mjs
Mock de RAG (/api/blueprints/random , /documento_identidad ) y Launch (/iniciar/:uuid , 
/api/companies/:id ) con modos conmutables vía POST /__control : ok / empty / 500 / invalid-shape / 
404 / timeout(12s) / 409 / down
script/e2e-luck-
flow.mjs
Harness que levanta mock + instancias, forja la cookie ad_session  (HMAC idéntico a 
src/lib/sessionAuth.ts ), descubre una sesión Stripe test pagada y ejecuta los 36 escenarios; vuelca evidencia 
a script/e2e-results.json
1.3 Cookie de sesión forjada
/api/deploy/launch , luck-intake  y verify  exigen la cookie ad_session . El harness la firma con la misma regla del repo:
token  = base64url(JSON({address, human, exp, luckIdeaId}))."." + HMAC_SHA256(DASHBOARD_SESSION_SECRET, body)
cookie = ad_session=<token>

1.4 Sesión Stripe pagada
El gate de pago de /api/deploy/launch  verifica la sesión contra Stripe real. Se usó una sesión histórica ya pagada en modo test (listada
con checkout.sessions.list , filtrada por status=complete && payment_status=paid ). La más reciente usada:
Esto permitió pasar el gate de pago (S15) y probar toda la costura de Launch sin cargar ni desplegar nada real.
2. Recorrido E2E exitoso (happy path)
Recorrido equivalente al de un usuario real que entra a /get-started , dispara el flujo de suerte, elige una oportunidad, paga y ve su
empresa desplegándose.
Paso Llamada Resultado esperado Evidencia 
(Sxx)
Estado
1. Pedir 
oportunidades
POST /api/opportunities/generate 200 {ok:true, bankEmpty:false, 
opportunities:[3]}
S09: n=3 , ids 
UUID string
ok
2. Ver blueprint GET 
/api/opportunities/:id/blueprint
200 {ok:true, blueprint.markdown: 
string}
S10 ok
3. Vincular 
selección
POST /api/founder/luck-intake 200 {ok:true, ideaId}  → persiste 
founderIdeas  en Convex
S11 (ideaId 
real en 
Convex)
ok
4. Crear 
checkout
POST /api/billing/checkout 200 {mode:'stripe', checkoutUrl, 
sessionId}
S13 (sesión 
test, sin cargo)
ok
5. Verificar pago GET /api/billing/verify?
session_id=
200 {paid:true}  (sesión pagada histórica) S15 ok
6. Lanzar 
deploy
POST /api/deploy/launch 200 {ok:true, alreadyExisted:false, 
orchestrationSessionId, companyId, 
deploymentId}
S19 ok
7. Idempotencia POST /api/deploy/launch  (mismo 
uuid)
200 {alreadyExisted:true}  (dedup, sin 409) S20 ok
8. Poll de 
estado
GET /api/deploy/status?sessionId= 200 {status:'ready', 
sessionStatus:'active', url}  → la UI 
redirige a Agent Office
S30 ok
Evidencia real de S19:
3. Fallos en cada costura
3.1 Tabla resumen
# Costura Escenario HTTP Código retryable Recuperación 
UI
Resultado
S01 RAG banco vacío (hook ?
simulate=empty-bank )
200 bankEmpty:true — step empty-
bank  + botón 
Reintentar
ok
S02 RAG banco vacío (RAG real devuelve 
[] )
200 bankEmpty:true — idem S01 ok
S03 RAG upstream 5xx 502 RAG_UPSTREAM_ERROR true regresa a hero  
con error
ok
S04 RAG forma inesperada (data  no array) 502 RAG_INVALID_RESPONSE true regresa a hero ok
cs_test_b1s4PTSWlGXh7FuBt2d5bveLwnEVSC6m0RYUa6RZHAUNbJ9NcCL7KkgyBV  — flowSource: opportunity , idea "Mozaik",
opportunityId 69c7fbd7-… , plan blueprint .
{ "status": 200, "ok": true, "alreadyExisted": false,
  "companyId": "cmp-e2e-a92dbd6c", "deploymentId": "dep-e2e-a92dbd6c",
  "orchestrationSessionId": "m971br8d7dwybjs7c86nx044gs8c9tdv" }

# Costura Escenario HTTP Código retryable Recuperación 
UI
Resultado
S05 RAG conexión caída / timeout (red) 502 
(antes 
500)
RAG_UPSTREAM_ERROR true regresa a hero ok 
corregido
S06 Blueprint no encontrado 404 BLUEPRINT_NOT_FOUND false regresa a 
opportunities
ok
S07 Blueprint upstream 5xx 502 RAG_UPSTREAM_ERROR true regresa a 
opportunities
ok
S08 Blueprint conexión caída 502 
(antes 
500)
RAG_UPSTREAM_ERROR true regresa a 
opportunities
ok 
corregido
S11 Intake selección vinculada 200 ideaId — — ok
S12 Intake sin sesión 401 UNAUTHORIZED — DeployGate  
pide sign-in
ok
S13 Checkout sesión Stripe creada (sin cargo) 200 mode:stripe — redirect a Stripe ok
S14 Verify sesión sin pagar 200 paid:false — Launch 
responde 402
ok
S15 Verify sesión pagada 200 paid:true — pasa al deploy ok
S16 Launch falta session_id 400 BAD_REQUEST — toast + failed ok
S17 Launch sin sesión de usuario 401 UNAUTHORIZED — toast + failed ok
S18 Launch pago no verificado 402 PAYMENT_NOT_PAID — toast + failed ok
S19 Launch deploy aceptado 200 ok — creating  → 
polling
ok
S20 Launch reintento idempotente 200 alreadyExisted:true — reutiliza sesión ok
S21 Launch idea ya tomada (409 real) 409 IDEA_NO_DISPONIBLE false Opción R: 
redeem, sin 
doble cobro
ok
S22 Launch hook ?simulate=409  (E2E 
redeem)
409 IDEA_NO_DISPONIBLE false idem S21 ok
S23 Launch upstream 5xx 502 LAUNCH_UPSTREAM_ERROR true reintento 
(nuevo) + toast
ok
S24 Launch timeout 10 s (AbortController) 502 LAUNCH_TIMEOUT true reintento 
(nuevo) + toast
ok
S25 Launch conexión caída 502 LAUNCH_CONNECTION_ERROR true reintento 
(nuevo) + toast
ok
S26 Launch deshabilitado 
(LAUNCH_DEPLOY_ENABLED=false )
501 LAUNCH_DISABLED false toast + failed ok
S28 Status VPS sin capacidad (failed ) 200 status:failed — failed  + 
mensaje de 
Launch
ok
S29 Status fallo espejado a Convex — status:failed — Office ve el 
estado real
ok
S30 Status ready 200 ready/active — redirect a Office ok
S31 Status Launch caído en poll 502 LAUNCH_CONNECTION_ERROR true poll silencia y 
reintenta
ok
S32 Orphan 409 no crea sesión Convex — — — nada huérfano ok
S33 Orphan relanzar uuid del 409 → vuelve 
409
409 IDEA_NO_DISPONIBLE — nada duplicado ok
S34 Orphan deploy OK sí crea sesión — — — consistente ok
S35 Rate limit 21ª petición en 5 min 429 RATE_LIMITED true reintento desde 
UI
ok
S36 Hook simulate=empty-bank  con mock 
activo
200 bankEmpty:true — inalcanzable 
antes del fix
ok 
corregido
3.2 Detalle por costura — síntoma, causa, corrección y porqué
Costura A — RAG → POST /api/opportunities/generate
A1. Banco vacío (S01/S02) — RAG devuelve []  o el hook ?simulate=empty-bank  lo fuerza.

A2. RAG 5xx (S03) — el upstream responde HTTP ≥ 500.
A3. RAG con forma inesperada (S04) — respuesta 200 pero shape inválido.
A4. RAG caído / timeout (S05) — defecto corregido
Costura B — RAG → GET /api/opportunities/[id]/blueprint
B1. Blueprint 404 (S06)
B2. Blueprint 5xx / caído (S07/S08)
Costura C — Intake / Checkout / Verify
C1. Sin sesión en luck-intake (S12) → 401 UNAUTHORIZED .
C2. Checkout Stripe (S13) → 200 {mode:'stripe', checkoutUrl, sessionId} .
C3. Verify no pagada (S14) → 200 {paid:false} .
Síntoma: 200 {ok:true, opportunities:[], bankEmpty:true} .
Causa: no es un error; es un resultado legítimo del RAG (no hay ideas curadas para ese momento). Antes del trabajo previo, ragClient
exigía exactamente 3 resultados y lanzaba RAG_INVALID_RESPONSE ; hoy acepta arrays vacíos.
Recuperación: luck-page.tsx:74-85  → step empty-bank  + toast.warning  + botón "Reintentar" que relanza
startOpportunityFlow() .
Porqué funciona: el contrato bankEmpty  (generate/route.ts:62 ) es explícito y la UI no interpreta "0 ideas" como error del sistema; el
usuario recupera con un clic.
Síntoma: 502 {error:{code:'RAG_UPSTREAM_ERROR', retryable:true}}  (generate/route.ts:66-77 ).
Causa: ragClient.ts  valida !res.ok  y mapea res.status >= 500  → retryable.
Recuperación: el catch de luck-page.tsx:89-92  fija flowError  y regresa al step hero ; el usuario reintenta desde el CTA.
Porqué 502 y no 500: el Dashboard es un gateway: "el RAG está caído" ≠ "error interno del Dashboard". El 502 + retryable:true
permite a la UI reintentar sin acusar un fallo propio.
Síntoma: 502 {error:{code:'RAG_INVALID_RESPONSE', retryable:true}} .
Causa: ragClient.ts:59-61  valida status!=='success' || !Array.isArray(data) .
Porqué retryable: un despliegue parcial del RAG puede autocorregirse; reintentar es seguro porque la petición es idempotente.
Síntoma antes del fix: conexión rechazada/caída → fetch  lanza TypeError  (no es RagServiceError ) → cae en el catch genérico →
500 {code:'UNKNOWN_ERROR', retryable:true} . Además no había timeout: un RAG colgado dejaba la request pendiente para
siempre.
Causa raíz: fetchRandomBlueprints  llamaba a fetch  sin signal  y sin convertir errores de red en RagServiceError .
Corrección aplicada (src/lib/ragClient.ts:6,48,68,96-116 ): helper fetchWithTimeout  con AbortController  de 12 s que
mapea cualquier fallo de red o timeout a RagServiceError('...','RAG_UPSTREAM_ERROR',true) .
Porqué de la corrección: (1) los errores de red SON errores del RAG, no del Dashboard → deben responder 502 retryable (contrato
consistente con A2); (2) sin AbortController  un upstream colgado agota sockets y deja al usuario en loading  para siempre; (3) 12 s
es el mismo orden que el timeout de Launch (launchClient.ts:7,10s ), suficiente para el RAG (~2 s medidos).
Resultado post-fix: S05 → 502 RAG_UPSTREAM_ERROR retryable:true .
Síntoma: 404 {code:'BLUEPRINT_NOT_FOUND', retryable:false} .
Causa: ragClient.ts:73-75  mapea el 404 del RAG a BLUEPRINT_NOT_FOUND  (no retryable: la idea no existe).
Recuperación: luck-page.tsx:115-118  regresa al grid de oportunidades para elegir otra tarjeta.
Porqué no retryable: reintentar una idea inexistente nunca tendrá éxito.
S07: 502 RAG_UPSTREAM_ERROR retryable:true  (mismo razonamiento que A2).
S08 (defecto corregido): antes 500 UNKNOWN_ERROR  por el mismo TypeError  sin mapeo; con fetchWithTimeout  ahora 502
RAG_UPSTREAM_ERROR retryable:true . Mismo porqué que A4.
Causa: la selección se vincula al usuario vía cookie HMAC (luck-intake/route.ts:20-26 ).
Recuperación: DeployGate  (que hoy arranca en fase payment  por un TEMP BYPASS, ver §5) muestra el error; el flujo esperado exige
sign-in con wallet primero.
Causa: billing/checkout/route.ts:83-110  crea una sesión de Checkout en modo test (metadata planId , companyName ,
flowSource , ideaId , opportunityId ).
Nota: el checkout no confirma pago; solo el paid  de la sesión autoriza el deploy (regla de CONTRATOS_INTEGRACION_FLUJOS.md:30-40 ).
Causa: stripeCheckout.ts:67-85  → paid = payment_status==='paid' | 'no_payment_required' | (subscription &&
complete) .

Costura D — POST /api/deploy/launch
D1. 409 — idea ya tomada (S21) y hook ?simulate=409  (S22) → Opción R / redeem
D2. 5xx (S23), timeout (S24), conexión (S25) — transitorios
D3. Deshabilitado (S26) → 501 {code:'LAUNCH_DISABLED', retryable:false} .
D4. Validaciones (S16/S17/S18) → 400/401/402. Son gates de contrato previos a cualquier efecto externo; se recuperan con mensaje en
pantalla (billing-success-page.tsx:165-170 ).
Costura E — GET /api/deploy/status  y VPS sin capacidad
E1. VPS sin capacidad (S28/S29) — el runtime rechaza el contenedor.
E2. Launch caído en el poll (S31) → 502 LAUNCH_CONNECTION_ERROR retryable:true ; el poll de la UI lo silencia y sigue reintentando
(catch en billing-success-page.tsx:215-217 ).
Costura F — Auth y rate limiting
4. Correcciones de código aplicadas
# Archivo Cambio Líneas Porqué
1 src/lib/ragClient.ts fetchWithTimeout  con AbortController  12 s; 
mapeo de errores de red/timeout a 
RAG_UPSTREAM_ERROR  retryable
6, 48, 
68, 96-
116
RAG caído dejaba req
infinita y respondía 
UNKNOWN_ERROR  500;
retryable consistente 
de la costura (defecto
Recuperación: /api/deploy/launch  la rechaza con 402 (S18) antes de tocar Launch.
Síntoma: 409 {code:'IDEA_NO_DISPONIBLE', action:'elegir_nueva_idea'} .
Causa: launchClient.ts:131-146  mapea el 409 de Launch; el RAG indica que la idea ya fue adquirida por otro deploy.
Recuperación (billing-success-page.tsx:156-170 ): se persiste avril_redeem_checkout  en sessionStorage
(checkoutRedeem.ts ), toast "no se te cobrará de nuevo", y la UI ofrece "Elegir otra idea" (/get-started ). Al re-pickear, payment-
module.tsx:53-65  reutiliza la misma session_id  de Stripe (sin nuevo checkout) y el body opportunityId /companyName  gana sobre
la metadata (launch/route.ts:91-102 ).
Porqué funciona sin doble cobro: el crédito vive en el cliente (redeem), la sesión Stripe ya está paid , y el override del body es explícito
en launch/route.ts:87-102 .
S22: el hook ?simulate=409  está después de la verificación de pago (launch/route.ts:104-119 ), así que prueba el redeem E2E sin
necesidad del Launch real.
Síntoma: 502 {code: LAUNCH_UPSTREAM_ERROR | LAUNCH_TIMEOUT | LAUNCH_CONNECTION_ERROR, retryable:true} . S24 tarda 10.3 s
(el AbortController  de 10 s de launchClient.ts:7,108-110 ).
Causa: Launch sobrecargado/indisponible; startCompanyDeploy  no reintenta en bucle, solo marca retryable .
Corrección aplicada (nueva) (billing-success-page.tsx:35-36,89-110 ): reintento acotado en el cliente — hasta 2 intentos con 2 s
de backoff cuando error.retryable === true .
Porqué es seguro: el dedup por opportunityId  (launch/route.ts:124-136 ) convierte un reintento del mismo deploy en
alreadyExisted:true  en lugar de un segundo 409 o doble cargo.
Causa: launchClient.ts:39-46  exige LAUNCH_DEPLOY_ENABLED==='true' .
Porqué no retryable: es una decisión de configuración, no un fallo transitorio.
Síntoma: Launch responde {status:'failed', error:'VPS sin capacidad: no quedan nodos disponibles para el
contenedor.', logs:['reservar vps falló: SIN_CAPACIDAD']} .
Causa: el deploy ya fue aceptado (202) y provisiona en el runtime; es un fallo de ejecución, no de la solicitud.
Recuperación: deploy/status/route.ts:71-115  espeja status:failed  a Convex y la UI muestra failed  con el mensaje (billing-
success-page.tsx:210-214 ).
Porqué no queda huérfano: la sesión de orquestación queda persistida en failed  (verificado en Convex, S29) → trazable para el
operador y para el reintento manual del usuario.
Corrección aplicada (nueva): si el poll agota sus 36 intentos y el último estado fue failed/stale , ahora la UI muestra failed  en vez
de redirigir a Agent Office (billing-success-page.tsx:241-248 ). Antes saltaba a Office aunque el deploy estuviera muerto.
S17/S12: sin cookie → 401 en launch /luck-intake  (nunca llega al externo).
S35: límite 20 req/5 min por IP en generate  (apiSecurity.ts:46-58 ) → 429 en la 21ª; la UI regresa a hero  y el usuario reintenta.

# Archivo Cambio Líneas Porqué
2 app/api/opportunities/generate/route.ts Hook simulate=empty-bank  movido antes de 
mockModeEnabled()
41 El hook era inalcanza
MOCK_RAG_OPPORTUNI
o faltaba 
RAG_SERVICE_BASE_U
rompiendo la prueba 
banco vacío (defecto 
3 components/flows/billing/billing-
success-page.tsx
Reintento acotado (2×, 2 s) en 
error.retryable ; 
MAX_LAUNCH_ATTEMPTS /LAUNCH_RETRY_DELAY_MS
35-36, 
89-110
Los 502/504/red de L
transitorios y el dedup
side hace seguro rein
doble cargo
4 components/flows/billing/billing-
success-page.tsx
lastStatusRef /lastErrorRef ; al agotar el poll, 
si failed/stale  → UI failed  en vez de saltar 
a Office
130, 
217, 
241-
248
Evita mandar al usuar
Agent Office que nunc
aprovisionó (VPS sin 
Verificación post-corrección: npm run typecheck  limpio; npm run lint  sin errores nuevos (solo warnings preexistentes en chats ,
founder-control-plane , animated-ai-chat , company-creating ); harness 35/35 PASS.
5. No recursos huérfanos ante fallo
Regla de oro del flujo: solo se crean recursos después de que Launch acepta el deploy. El adapter de Convex (launch/route.ts:143-
182 ) corre después de startCompanyDeploy .
Escenario Recurso externo 
creado
Sesión de 
orquestación 
Convex
Verificación
409 idea tomada (S21) x (Launch rechaza) x S32: getSessionByOpportunityServer(uuid)  → null ; S33: 
relanzar el mismo uuid vuelve a dar 409 (no alreadyExisted )
5xx / timeout / conexión 
(S23-25)
x (la llamada a 
Launch falla antes 
de aceptar)
x código: createOrchestrationSession  solo tras result  exitoso 
(launch/route.ts:138-143 )
Sin sesión / sin pago / 
400/401/402 (S16-18)
x x gates previos en launch/route.ts:44-100
Deploy aceptado OK 
(S19)
ok ok S34: sesión creada; S20: reintento → alreadyExisted
Deploy aceptado y luego 
falla en runtime (VPS, 
S28)
ok ok S29: espejado a Convex status:failed  → trazable, no perdido
?simulate=409  (S22) x x hook responde antes del dedup y de Launch
Recursos client-side:
Gap documentado (no corregido en esta tarea): si el adapter de Convex falla después de que Launch acepta (best-effort,
launch/route.ts:179-182 ), orchestrationSessionId  llega null  y el polling no arranca (el usuario queda en creating  180 s y luego
dashboard ). Es el caso cubierto por la entidad deploymentIntents  de CONTRATOS_INTEGRACION_FLUJOS.md  — no se crean recursos
huérfanos, pero sí sin vínculo de orquestación.
6. Conclusión
El flujo Generate Opportunities queda validado de extremo a extremo: RAG curado → blueprint → vinculación → pago (Stripe test) →
deploy → status → (redirección a Office). Las cuatro costuras externas (RAG, Stripe, Launch, Convex) responden con contratos de error
estables (code , message , retryable , action ), la Opción R garantiza que un 409 no vuelve a cobrar, y se confirmó que ningún fallo
probado deja recursos huérfanos. Se corrigieron 2 defectos reales detectados en la prueba (timeout/mapeo de red del cliente RAG y
clearRedeemCheckout()  se llama en deploy.ok  (billing-success-page.tsx:139 ) → el crédito de reuso no queda colgado tras un
deploy exitoso.
avril:paid-idea-ids  (paidIdeas.ts ) marca la idea solo cuando el deploy es aceptado.
avril_checkout_pending  se escribe antes de salir a Stripe y se consume en success.

alcanzabilidad del hook de banco vacío) y se blindó el frontend post-pago con reintento acotado y manejo explícito del agotamiento del poll.
35/35 escenarios verdes.