# INT-001-CONTRATO-integracion-v51

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/integration/INT-001-CONTRATO .pdf`  
**Emitted:** 2026-08  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Plan integración Flujo B v5.1.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

1. Introducción y contexto estratégico de la integración
La consolidación del Flujo B ("Voy a tener suerte") constituye el pilar de conversión rápida del ecosistema, permitiendo al
usuario transitar desde la exploración de ideas curadas mediante RAG (Retrieval-Augmented Generation) hasta la
implementación de infraestructura operativa en un ciclo de fricción mínima. Esta versión v5.1 integra las resoluciones del
"REPORTE A LAUNCH" (2026-08-10) y el acuerdo de "RESPUESTAS" (2026-08-11), corrige inconsistencias detectadas entre
la especificación original v5 y su reescritura posterior, y confirma la transición de una arquitectura de prototipado hacia un
modelo de resiliencia operativa.
El propósito comercial es democratizar el acceso a estructuras empresariales agénticas, permitiendo que el usuario elija
"Blueprints" de alta fidelidad validados por el motor de RAG. Técnicamente, este documento resuelve bloqueos de
concurrencia, normalización de identidades y protocolos de transferencia de archivos (SCP), estableciendo contratos que
garantizan que Frontend, Backend y DevOps operen bajo una única fuente de verdad técnica.
2. Actores, capas y filosofía "Server-to-Server"
El API Dashboard (Next.js) actúa como orquestador central y único punto de mediación entre el Cliente (navegador), Avril-
RAG (FastAPI + Supabase, banco de ideas) y Launch (runtime de ejecución sobre VPS Contabo).
Justificación de la mediación (Defensa en Profundidad):
Glosario técnico de identificadores
Identificador Significado y origen Visibilidad 
/ Notas
opportunityId UUID del RAG que identifica la idea en el banco. Público.
founderIdeaId Registro de la idea (elegida o capturada) en Convex. Interno 
Dashboard.
chatId Identificador de la conversación y el historial de intake. Persistente.
deploymentIntentId Intento comercial único de despliegue (Fase 1). Único por 
pago.
stripeCheckoutSessionId Evidencia externa e inmutable del pago procesado. Metadata 
Stripe.
orchestrationSessionId Sesión operativa en Convex (Dashboard/Agent Office). Gestión de 
estado.
deploymentId UUID de orquestación generado por Launch. Retornado 
en 202.
vpsRef Identificador interno del servidor (targetServerId). No 
expuesto 
en 202.
containerRef Referencia determinista del contenedor: oc-<companyId> . Calculado.
companyId Nombre normalizado de la empresa. Fórmula: 
metadata.nombre.toLowerCase().replace(/\s+/g,'_').replace(/[^a-
z0-9_-]/g,'') .
Generado 
por Launch.
Regla de negocio crítica: "Un pago = Un despliegue". El pago está vinculado a una intención de despliegue atómica, con
controles de idempotencia para mitigar doble cobro y colisiones.
3. Secuencia completa del ciclo de vida del Flujo B
Seguridad criptográfica: JWT con firma asimétrica RS256 requiere llaves privadas que jamás deben exponerse al
cliente. Launch conserva private_key.pem ; RAG valida con public_key.pem .
Gestión de red: Whitelisting de IPs para que Launch y RAG solo acepten peticiones de servidores autorizados.
Evasión de CORS y control de TTL: Centralización de peticiones, TTL ≤ 60s para tokens de un solo uso.

4. Contratos de datos y payloads JSON
Frontend ↔ Dashboard: generación de oportunidades
Dashboard ↔ RAG: banco de ideas (fuente real de las 3 ideas)
Dashboard ↔ RAG: contrato interno de reserva
1. Activación de oportunidades: El Frontend invoca POST /api/opportunities/generate  (ruta del Dashboard).
Internamente, el Dashboard llama a GET /api/blueprints/random  en el RAG, que filtra por estatus publicada  y
devuelve 3 ideas. (Se aclara explícitamente la relación entre ambos endpoints, que en ambas versiones anteriores
aparecían sin conexión clara entre sí.)
2. Visualización del Blueprint: GET /api/opportunities/{id}/blueprint  renderiza el documento de identidad en
Markdown (Tailwind Typography).
3. Persistencia de Intake: La elección del usuario se registra en Convex bajo el origen rag_opportunity , vinculando el
opportunityId .
4. Proceso de Stripe Checkout: Se genera el checkout incluyendo el opportunityId  en la metadata de la sesión.
5. Redirección y verificación: Tras el pago, el usuario llega a /billing/success , donde se invoca la verificación de
estado paid .
6. Disparo de despliegue: El Dashboard invoca POST /iniciar/{uuid}  en el módulo Launch (endpoint real acordado con
Manu — ver INT-001-CONTRATO). Launch responde HTTP 202 Accepted e inicia la orquestación asíncrona. (Corregido:
la reescritura lo había renombrado a POST /api/deploy/launch ; ese nombre se conserva únicamente como la ruta
pública del Dashboard hacia el frontend — ver punto 7 — pero la llamada real Dashboard→Launch es
/iniciar/{uuid} .)
7. Sincronización de estado (dos capas distintas, antes confundidas en una sola):
Frontend ↔ Dashboard: GET /api/deploy/status  — expone eventos sintéticos (deploy.status , deploy.ready )
que alimentan el timeline del Agent Office.
Dashboard ↔ Launch: GET /api/companies/{deploymentId}  — es el polling real contra el runtime de Launch,
hasta alcanzar el estado ready .
8. Handoff a Agent Office: Tras el healthcheck (hasta 180s), se entrega el acceso al runtime operativo.
// POST /api/opportunities/generate
{
  "ok": true,
  "bankEmpty": false,
  "opportunities": [
    {
      "id": "uuid-rag-123",
      "name": "Octolens",
      "score": 92,
      "difficulty": "low",
      "monetizationSpeed": "2-4 semanas"
    }
  ]
}
// GET /api/blueprints/random
{
  "status": "success",
  "data": [
    { "id": "uuid-1", "nombre_empresa": "Octolens", "score": 92 },
    { "id": "uuid-2", "nombre_empresa": "Qbrin", "score": 78 },
    { "id": "uuid-3", "nombre_empresa": "Solara", "score": 65 }
  ]
}

Dashboard ↔ Launch: inicio de despliegue
Corrección: se estandariza el campo booleano a success  (no ok ), conforme a la decisión ya documentada en la v5
original: "el campo message ha sido eliminado/omitido en v5 a favor de success (bool)". La reescritura había introducido
ok  de forma inconsistente con el resto del contrato. Se conservan de la reescritura los campos útiles alreadyExisted ,
orchestrationSessionId  y timestamps  por ser adiciones válidas, no contradictorias.
Dashboard ↔ Launch: polling de estado de despliegue
Pendiente de confirmar con Launch: la reescritura mostraba la URL final como dominio
(https://octolens.avril.ai/#token=xyz ) en vez de IP:puerto. Se conserva aquí el formato IP:puerto de la v5 original
porque coincide con el reporte forense del incidente SCP (VPS 169.58.60.22). Si ya existe proxy de dominio en
producción, actualizar este campo y notificarlo al equipo de frontend.
Manejo de errores unificado
Código HTTP Retryable Causa raíz técnica
PAYMENT_NOT_PAID 402 No Sesión de Stripe no confirmada como paid .
// GET /api/blueprints/{uuid}/contrato
{
  "status": "success",
  "data": {
    "id": "uuid-rag-123",
    "params_json": {
      "metadata": { "nombre": "Octolens" },
      "dna": { "identity": "...", "soul": "..." },
      "departments": [ ]
    },
    "_pipeline": { "version": "1.1.0" }
  }
}
// POST /iniciar/{uuid}
// Response: HTTP 202 Accepted
{
  "success": true,
  "alreadyExisted": false,
  "deploymentId": "ab9f7425-597f-4097-a9cc-fb1bc1c60ee4",
  "companyId": "octolens",
  "status": "pending",
  "orchestrationSessionId": "convex-session-789",
  "timestamps": { "created": "2026-08-10T14:50:00Z" }
}
// GET /api/companies/{deploymentId}
{
  "success": true,
  "status": "ready",
  "companyId": "octolens",
  "url": "http://169.58.60.22:8080/#token=master_token",
  "containerRef": "oc-octolens",
  "metrics": { "cpu": "12%", "mem": "156MB" },
  "logs": ["docker-up complete", "healthcheck passed"],
  "timestamps": { "ready_at": "2026-08-10T14:53:00Z" }
}

Código HTTP Retryable Causa raíz técnica
BLUEPRINT_NOT_FOUND 404 No UUID inexistente en el RAG.
IDEA_NO_DISPONIBLE 409 No Conflicto de reserva atómica en el RAG (activa 
Opción R).
RATE_LIMITED 429 Sí Exceso de peticiones por IP en adapters.
RAG_UPSTREAM_ERROR  / 
RAG_INVALID_RESPONSE
502 Sí RAG fuera de línea o respuesta ≠ 3 ideas / 
malformada.
LAUNCH_TIMEOUT 502 Sí El inicio de orquestación superó los 10s.
LAUNCH_UPSTREAM_ERROR 502 Sí Módulo de Launch fuera de línea o error 5xx.
Corrección: la v5 original tenía dos tablas de errores que no coincidían entre sí (una con 401/404, otra sin ellos); la
reescritura eliminó RATE_LIMITED  y RAG_UPSTREAM_ERROR  sin justificación y agregó RAG_INVALID_RESPONSE . Esta tabla
unifica ambas listas como versión canónica única. Falta confirmar con el equipo: si 401 Unauthorized  (sesión/JWT
inválido) sigue siendo relevante como código independiente — se omitió en ambas versiones recientes pese a estar en la
v5 original.
5. Matriz integral de estados y transiciones
Fase Estado RAG (Idea) Estado Launch (Runtime) Estado Convex (Agent Office)
Construcción borrador – –
Curaduría revisada – –
Disponibilidad publicada – –
Handoff reservada pending queued
Provisión reservada provisioning spawning
Operación adquirida ready active
Fallo – failed  / stale failed
Nota crítica: no existe el estado active  en Launch; su estado terminal de éxito es ready . Es responsabilidad del
Dashboard mapear ready  → active  en Convex. El RAG implementa PG_Cron y Compare-and-Swap (CAS) en Postgres
para que la transición publicada →reservada  sea atómica, evitando doble venta de un Blueprint.
6. Los 8 puntos pactados con Launch
Corrección: los puntos 5 y 7 estaban ausentes por completo en la reescritura y se reincorporan aquí, ya que son
acuerdos cerrados con Launch y afectan directamente el diseño (evitan reintroducir el bridge legacy y explican por qué el
Dashboard debe implementar el patrón single-flight del punto siguiente).
7. Arquitectura de control de errores y casos borde
Gestión de banco vacío: si el RAG no tiene ideas disponibles, se emite bankEmpty: true , habilitando reintento manual en
el frontend sin frustrar al usuario.
1. Protocolo HTTP 202: el inicio de despliegue es estrictamente asíncrono.
2. Identidad determinista: companyId  se genera con la fórmula indicada en la sección 2.
3. Convención de contenedores: containerRef  será siempre oc-<companyId> .
4. Inyección de DNA: POST /iniciar/{uuid}  genera e inyecta openclaw.json  y docker-compose.yml  (Identity, Soul,
Agents, Tools).
5. Runtime completo: se confirma que /iniciar/{uuid}  corre el proceso completo, eliminando la necesidad del bridge
legacy spawn-from-opportunity .
6. Healthcheck de red: el sistema espera hasta 180s antes de marcar el estado como ready .
7. Capacidad de VPS: Launch verifica disponibilidad de slots en el VPS (Contabo) o dispara auto-provisioning si queda ≤ 1
slot.
8. Idempotencia manual: la deduplicación de peticiones recae en el Dashboard; Launch no mantiene deduplicación
propia por UUID en v5.

Opción ante 409 post-pago:
Fix de carrera de deploy (Single-Flight): para mitigar el doble POST causado por el StrictMode de React en desarrollo, se
implementó un patrón de single-flight en billing-success-page.tsx : un mapa de tareas a nivel de módulo hace que
múltiples montajes del componente reutilicen la misma promesa de despliegue, evitando colisiones de reserva (409). Este fix
es necesario precisamente porque, según el punto 8 de la sección 6, Launch no deduplica por su cuenta.
8. Reporte técnico de resolución del bloqueo SCP
9. Matriz de seguridad y protección de datos
Se persiste el session_id  en sessionStorage  bajo la clave avril_redeem_checkout .
El usuario elige una nueva idea sin cargo adicional.
En app/api/deploy/launch/route.ts , el opportunityId  enviado en el body tiene prioridad sobre la metadata original
de la sesión de Stripe.
Entorno: despliegue de la empresa octolens  en VPS Contabo (IP 169.58.60.22 ).
Sesión afectada: ab9f7425-597f-4097-a9cc-fb1bc1c60ee4 .
Síntoma: fallo sistemático en el paso docker-up , ~4 segundos después de la creación (unexpected filename: . ).
Causa raíz: incompatibilidad de OpenSSH ≥ 9.0 con el sufijo /.  en rutas fuente de SCP — el nuevo backend SFTP no
expande globs de shell y lo trata como nombre de archivo literal inexistente.
Diagnóstico adicional: el error "failed with both key and password" fue un falso positivo de autenticación, provocado por
el fallo del protocolo al listar archivos.
Resolución: migración recomendada a rsync , o uso del flag legacy -O  en el comando SCP del servidor.
Mitigación en Dashboard: se corrigió el bug de ctx.db.patch  en Convex (convex/serverOrchestration.ts ) que
borraba el spawnRequestId  al recibir valores undefined , lo cual interrumpía el polling y dejaba la sesión en estado
spawning  permanente.
Autenticación de servicios: JWT RS256, TTL ≤ 60s, para toda comunicación Dashboard↔RAG↔Launch.
Integridad de sesión: cookies ad_session  firmadas con HMAC-SHA256.
Seguridad de red: whitelisting de IPs para los endpoints /contrato  y /status .
Consistencia de datos: Compare-and-Swap (CAS) en base de datos para que el cambio publicada →reservada  sea
atómico, previniendo doble venta de un Blueprint.