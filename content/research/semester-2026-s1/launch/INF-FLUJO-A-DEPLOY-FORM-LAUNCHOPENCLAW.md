# INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW.pdf`  
**Emitted:** 2026-08-12  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Flujo A comercial; no mezclar con Flujo B.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
INF-FLUJO-A: Despliegue del Form (ContratoAvril) vía
LaunchOpenClaw
Fecha: 2026-08-12
1. Contexto
El Flujo A permite a un usuario escribir su idea en el formulario del wizard, y que el sistema
genere y despliegue una empresa agéntica de extremo a extremo:
Antes de esto, el Form dependía del camino genérico del bridge (runOpenClawSpawn ), que
no representaba fielmente la idea del fundador ni sus parámetros. Estos cambios introducen
un contrato propio del wizard (avril_wizard_v1 ) que el Dashboard genera y
LaunchOpenClaw valida, mapea y despliega por el mismo pipeline estándar de empresa.
Los cambios responden a las tareas asignadas del Flujo A:
Tarea Qué cubren los cambios
Tarea 1 — INT-001-
CONTRATO: plan de 
integración frontend↔API
Contratos request/response reales implementados entre 
el Frontend (Dashboard) y la API de despliegue 
(LaunchOpenClaw).
Tarea 2 — Nuevo contrato 
para el Wizard
Definición y validación del contrato avril_wizard_v1  
en ambas capas.
Tarea 3 — INT-005-E2E-
FALLOS
Manejo de fallos en la costura de despliegue: reintentos 
con backoff, validación previa, sesiones no huérfanas y 
estados de error trazables.
captura en el wizard
  → borrador de empresa (draft)
  → contrato de despliegue (ContratoAvril)
  → POST /api/companies de LaunchOpenClaw
  → pipeline de aprovisionamiento (scheduler → DNA → docker → healthcheck)
  → sesión de orquestación vinculada
  → Agent Office
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
1 / 9

2. Tarea 1 — INT-001-CONTRATO: contratos de integración
implementados
El plan de contratos definido en `INT-001-CONTRATO se implementa en estos commits del
lado del Flujo A.
2.1 Frontend → API de despliegue (request)
El Frontend ya no envía directamente el contrato de empresa; lo envuelve en una ruta de
orquestación que decide el destino:
Capa Request Contenido
Dashboard → 
Dashboard
POST /api/orchestration/spawn-from-
opportunity
{ opportunity, 
contrato, ideaId, 
intakeSource: 
'form_intake' }
Dashboard → 
LaunchOpenClaw
POST 
{LAUNCH_OPENCLAW_URL}/api/companies
ContratoAvril  
(avril_wizard_v1 )
Payload de ejemplo que el Dashboard envía a POST
{LAUNCH_OPENCLAW_URL}/api/companies  (shape de buildContratoAvrilFromWizard  /
ContratoAvrilSchema ):
{
  "contrato_tipo": "avril_wizard_v1",
  "version": "1.0.0",
  "idea": {
    "nombre": "FitNudge AI",
    "idea_original": "Coach de nutrición por IA que ajusta los hábitos 
alimenticios del usuario según su rutina y presupuesto.",
    "problema": "Las personas no logran mantener hábitos alimenticios 
porque los planes genéricos no se adaptan a su vida real.",
    "cliente_objetivo": "Jóvenes profesionales de 25-40 años que quieren 
comer mejor sin dietas estrictas.",
    "propuesta_valor": "Coach de nutrición por IA que ajusta los hábitos 
alimenticios del usuario según su rutina y presupuesto. · Suscripción 
mensual · SaaS",
    "monetizacion": ["Suscripción mensual"],
    "modelo_negocio": ["SaaS"],
    "canales": ["Instagram", "TikTok"],
    "nivel_automatizacion": "Alta",
    "perfil_riesgo": "balanced"
  },
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
2 / 9

Nota: _pipeline  y deploy.telegram_token  son opcionales; propuesta_valor
concatena idea_original · monetizacion · modelo_negocio  como lo genera el builder.
La ruta de orquestación solo deriva a LaunchOpenClaw cuando se cumplen las tres
condiciones (ver app/api/orchestration/spawn-from-opportunity/route.ts ):
Si llega un contrato  en form_intake  y las condiciones no se cumplen, la ruta responde
400  sin tocar el launcher:
2.2 API de despliegue → Frontend (response)
LaunchOpenClaw responde con el formato del Flujo A ya documentado en INT-001-
CONTRATO.md :
202 — Despliegue iniciado:
  "fundador": {
    "nombre": "Ana",
    "mercados": ["México", "Latinoamérica"],
    "idiomas": ["español", "inglés"],
    "horas_semana": "10-20",
    "habilidades": ["marketing digital", "producto"]
  },
  "deploy": {
    "idioma_preferido": "es",
    "modelo_ceo": "nvidia/nemotron-3-ultra-550b-a55b"
  }
}
1. intakeSource === 'form_intake'
2. contrato.contrato_tipo === 'avril_wizard_v1'  con idea.nombre  presente
3. LAUNCH_OPENCLAW_URL  configurada
Contrato malformado → "contrato is malformed for form_intake deploy"
URL sin configurar → "LAUNCH_OPENCLAW_URL is not configured"
{
  "success": true,
  "deploymentId": "uuid-v4",
  "companyId": "nombre_empresa_slug",
  "status": "pending",
  "timestamps": { "created": 1721234567890 }
}
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
3 / 9

400 — Error de validación (Zod):
503 — Sin capacidad y 404 — Deployment not found se mantienen del contrato
existente.
2.3 Vinculación con la sesión de orquestación
El Dashboard mapea la respuesta de LaunchOpenClaw hacia la sesión de Agent Office
(src/lib/runOpenClawContractDeploy.ts:179-191 ). El 202 de POST /api/companies
solo envía success , deploymentId , companyId , status  y timestamps ; de ahí solo dos
campos se guardan en la sesión:
Campo 
LaunchOpenClaw
Campo de sesión en 
Convex
¿Se envía 
en el 202?
Uso
deploymentId  (o 
id )
spawnRequestId ✅  Sí Id de despliegue a 
rastrear
companyId companyId ✅  Sí Empresa creada por 
LaunchOpenClaw
Nota: el cliente también intenta leer vpsRef /vpsId  y containerRef /containerId  con
fallback defensivo, pero no vienen en el 202 ni en GET /api/companies/:id  (que solo
expone success , deploymentId , companyId , status , url , error , metrics ,
timestamps , logs ), por lo que quedan null  y no se persisten. El único dato de acceso
que se obtiene después es la url  del runtime cuando el deploy queda ready .
La sesión se crea con provider: 'launch-openclaw'  (campo nuevo en el schema de
Convex) para distinguir el origen del deploy, y al confirmar el aceptado se persisten
spawnRequestId  y companyId  (vpsRef /containerRef  quedan sin valor mientras el 202
no los incluya).
La ruta spawn-from-opportunity  devuelve además deploymentId  y launchCompanyId
junto a sessionId , para que la UI pueda resolver el estado del despliegue.
3. Tarea 2 — Nuevo contrato para el Wizard: ContratoAvril
(avril_wizard_v1 )
{
  "success": false,
  "error": "Validation failed",
  "errors": [ { "field": "idea.nombre", "message": "..." } ]
}
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
4 / 9

3.1 Lado Dashboard — generación del contrato
src/modules/founder/contratoAvril.ts :
El wizard construye el contrato al pasar al paso blueprint  y lo persiste en el draft
(ideaIntakeDraft.contrato ) para sobrevivir recargas.
3.2 Lado LaunchOpenClaw — validación y mapeo
src/schemas.ts :
Derivación Lógica
companyId Slug de idea.nombre  (minúsculas, _  por espacios)
plandeempresa Líneas ES/EN de idea, problema, cliente objetivo, 
monetización, modelo de negocio, canales y automatización
Departamentos Por perfil_riesgo : conservative  → researcher, 
compliance_guard, ops_coordinator, brand_guardian; 
ambitious  → scout, growth_operator, publisher, 
brand_guardian; balanced  → researcher, ops_coordinator, 
publisher, brand_guardian. Cada uno con objetivo, KPI, 
herramientas, skills y colaboradores
mainAgent  (CEO) Soul con fundador, mercado, tiempo disponible, perfil de riesgo 
y misión (ES/EN); skills de monetización, modelo de negocio, 
canales y automatización
Define el tipo ContratoAvril  con contrato_tipo: 'avril_wizard_v1'  y version:
'1.0.0' .
buildContratoAvrilFromWizard(answers, options)  traduce las respuestas del
wizard (WizardAnswers ) al contrato:
idea : nombre, idea original, problema, cliente objetivo, propuesta de valor
(concanena idea + monetización + modelo de negocio), monetización, modelo de
negocio, canales, nivel de automatización y perfil_riesgo .
fundador : nombre, mercados, idiomas, horas_semana , habilidades.
deploy : idioma_preferido  (es /en , detectado de los idiomas o forzado por
opción), modelo_ceo  (por defecto nvidia/nemotron-3-ultra-550b-a55b ) y
telegram_token  opcional.
_pipeline  opcional para provenance.
ContratoAvrilSchema  (Zod estricto): valida contrato_tipo , version  (semver
MAJOR.MINOR.PATCH), la estructura completa de idea , fundador , deploy  y
_pipeline  opcional.
mapContratoAvrilToInternal() : traduce el contrato del wizard al formato interno que
consume el pipeline de despliegue (InternalRequest ), derivando:
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
5 / 9

Derivación Lógica
Scores score_empresa_agentica  78/84/90 · score_viabilidad  
92/86/82 · score_automatizacion  60/80/92 según perfil
Límites De fundador.horas_semana : 40+ → 10 iteraciones / 1800s · 
20-40 → 7 / 1200s · 10-20 → 5 / 900s · resto → 3 / 600s. 
tope_gasto_usd  30/50/80 según perfil
contexto_empresa  y 
orquestador
Flujo secuencial, agente de entrada/salida, conceptos clave e 
integraciones derivadas de los campos del wizard
3.3 Separación de contratos por flujo (actualizado)
Inicialmente (f68f730 ) POST /api/companies  hacía una detección dual por
contrato_tipo === 'avril_wizard_v1'  para decidir entre ContratoAvrilSchema  y
ContratoEmpresaSchema . Posteriormente, el commit 2947f2f  («separación de contratos
por flujo») eliminó esa detección dual:
Ambos formatos convergen en el mismo pipeline de despliegue (provisionCompany ).
Enviar el contrato equivocado a un flujo devuelve HTTP 400.
4. Tarea 3 — INT-005-E2E-FALLOS: manejo de fallos en la
costura de despliegue (Flujo A)
Los cambios implementan el manejo de fallos de la costura Dashboard →
LaunchOpenClaw, sin dejar el sistema en estado inconsistente.
4.1 Reintentos con backoff
src/lib/runOpenClawContractDeploy.ts  implementa el envío a POST /api/companies
con:
4.2 Ciclo de vida de la sesión ante fallos
POST /api/companies  (Flujo A) ahora valida solo ContratoAvrilSchema  y mapea
con mapContratoAvrilToInternal .
POST /iniciar/:uuid  (Flujo B) valida solo ContratoEmpresaSchema  y mapea con
mapContratoToInternal .
Hasta 3 intentos (SPAWN_MAX_ATTEMPTS ).
Backoff exponencial: 4s → 8s (SPAWN_RETRY_BASE_MS * 2^(attempt-1) ).
Solo reintenta si el error es clasificado como retryable por isRetryableGatewayError
(errores de gateway, ECONNREFUSED , timeouts, etc.). Los errores de validación (400) no
se reintentan.
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
6 / 9

Momento Estado de sesión Evento registrado
Inicio del deploy spawning  (provider: 
'launch-openclaw' )
spawn.requested
Intento fallido 
(reintentable)
sigue spawning spawn.attempt_failed  (con 
intento y retryable )
Todos los intentos 
fallaron
failed  (con error  
acotado a 500 chars)
spawn.failed  (con httpStatus , 
attempts , kind: http/network )
Aceptado por 
LaunchOpenClaw
active  (con 
spawnRequestId  y 
companyId )
spawn.accepted
La sesión se crea antes de llamar al launcher y se marca failed  si el deploy no llega a
aceptarse, por lo que nunca queda un estado spawning  huérfano. El seed de agentes y el
vínculo del chat son best-effort (fallos aislados no rompen el flujo).
4.3 Errores expuestos al cliente
runOpenClawContractDeploy  distingue:
Código httpStatus Significado
CONFIG_ERROR 500 LAUNCH_OPENCLAW_URL  sin configurar
SPAWN_FAILED 502 LaunchOpenClaw rechazó o no respondió; mensaje 
incluye intentos si hubo reintentos
INTERNAL_ERROR — Declarado en el tipo de retorno, pero no emitido por 
runOpenClawContractDeploy  en este cambio
4.4 Caminos de error → estado resultante
Costura Condición Estado resultante
Contrato malformado en 
form_intake
validación en la 
ruta de 
orquestación
400  antes de crear sesión
LAUNCH_OPENCLAW_URL  
ausente
validación en la 
ruta y en el 
cliente
Sin sesión: la ruta responde 400  si 
llega un contrato form_intake ; el 
cliente devuelve CONFIG_ERROR  (500) 
solo si se invoca directo, y se emite 
antes de crear la sesión
LaunchOpenClaw no 
responde
reintentos 
agotados
Sesión failed  + spawn.failed
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
7 / 9

Costura Condición Estado resultante
LaunchOpenClaw devuelve 
respuesta no retryable (4xx 
o 503)
un solo intento Sesión failed  + spawn.failed
Sesión aceptada 202 Sesión active  con spawnRequestId  
y companyId
5. Detalle de los cambios
5.1 LaunchOpenClaw
Archivo Cambio
src/schemas.ts  
(+337)
PerfilRiesgoSchema , ContratoAvrilSchema  (Zod estricto) y 
mapContratoAvrilToInternal()
src/server.ts  
(+45/−13)
Valida ContratoAvrilSchema  exclusivo del Flujo A en POST 
/api/companies  (la posterior detección dual se eliminó en 
2947f2f : ContratoEmpresaSchema  pasó a POST 
/iniciar/:uuid )
5.2 Avril-Dashboard
Archivo Cambio
.env.example  (+3) Documenta LAUNCH_OPENCLAW_URL
src/modules/founder/contratoAvril.ts  
(+108, nuevo)
Tipo ContratoAvril  y 
buildContratoAvrilFromWizard()
src/lib/runOpenClawContractDeploy.ts  
(+223, nuevo)
Cliente de despliegue con retries y 
vínculo de sesión
app/api/orchestration/spawn-from-
opportunity/route.ts  (+59/−)
Enruta a contract-deploy solo para 
form_intake  + avril_wizard_v1 ; 
devuelve 
deploymentId /launchCompanyId
convex/schema.ts  (+2) Campos provider  y companyId  en 
sesiones
convex/serverOrchestration.ts  (+4) Persistencia de provider  y companyId
src/lib/convexServer.ts  (+4) Tipos de provider /companyId  en 
helpers de sesión
components/flows/idea/idea-build-
page.tsx  (+11/−)
Construye el contrato tras el wizard, lo 
pasa al hook y lo persiste
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
8 / 9

Archivo Cambio
src/hooks/useSpawnFromOpportunity.ts  
(+7/−)
Acepta y envía contrato  en el POST
src/lib/ideaIntakeDraft.ts  (+2) Campo contrato  en el draft del flujo
src/lib/runOpenClawSpawn.ts  (+2) Exporta isRetryableGatewayError
5.3 Acoplamiento entre cambios
El contrato que genera el Dashboard (buildContratoAvrilFromWizard ) es el mismo que
valida y mapea LaunchOpenClaw (ContratoAvrilSchema  +
mapContratoAvrilToInternal ). La versión 1.0.0  del tipo en contratoAvril.ts
corresponde a la estructura estricta del schema en schemas.ts .
6. Configuración requerida
Para activar el Flujo A real (LaunchOpenClaw en vez del bridge):
Sin esta variable, el Flujo A conserva el comportamiento previo (bridge): la ruta responde
400  si llega un contrato form_intake , y CONFIG_ERROR  (500) solo si se invoca el cliente
de despliegue directo.
7. Conclusión
Con estos dos cambios, el Flujo A conecta el Form con el pipeline real de LaunchOpenClaw:
# Avril-Dashboard
LAUNCH_OPENCLAW_URL=http://<host>:<puerto>
Tarea 1 (INT-001-CONTRATO): se materializan los contratos request/response
frontend↔API para el Flujo A, con validación estricta y errores detallados.
Tarea 2 (Nuevo contrato para el Wizard): nace avril_wizard_v1 , generado por el
Dashboard y validado/mapeado por LaunchOpenClaw, con departamentos, scores y
límites derivados del perfil y tiempo del fundador.
Tarea 3 (INT-005-E2E-FALLOS, Flujo A): el despliegue maneja reintentos, distingue
errores retryable/no retryable y garantiza que la sesión de orquestación nunca quede en
un estado inconsistente ante un fallo.
INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW
9 / 9