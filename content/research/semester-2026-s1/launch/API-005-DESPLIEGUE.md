# API-005-DESPLIEGUE

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/API-005-DESPLIEGUE_Reporte_Entregable.pdf`  
**Emitted:** 2026-06-24  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Reporte inicial API async; partes obsoletas según nota del PDF.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

API-005-DESPLIEGUE_Reporte_Entregable
API-005-DESPLIEGUE: Mejoras a la API de despliegue
de instancia de OpenClaw
Proyecto: LaunchOpenClaw
Fecha: 2026-06-24
Nota de actualización (estado al día de hoy):
Este es un reporte histórico del trabajo inicial de la API de despliegue asíncrono.
Varios puntos ya no reflejan el estado actual de LaunchOpenClaw:
El resto del informe (arquitectura asíncrona, deployment-store , logger ,
cleanupDeployment , formatos de respuesta base) sigue siendo válido como referencia
de diseño.
Contexto
La API de despliegue es la pieza central que recibe el contrato de parámetros (E0) —ya sea
desde el chat o desde el botón "Voy a tener suerte"— lo valida y dispara el
aprovisionamiento de una instancia de OpenClaw en Docker con sus subagentes, skills y
orquestador. Como es el punto por el que pasa toda creación de empresa, su robustez,
claridad de respuestas y manejo de errores son críticos para la experiencia y la operación.
Esta tarea agrupa mejoras sobre la versión existente de esa API.
Objetivo
POST /api/agents  (legacy) ya no existe — fue eliminado; no hay ruta
/api/agents .
POST /api/companies  ya no hace detección dual ni acepta el formato
ContratoEmpresaSchema /legacy. Hoy es exclusivo del Flujo A
(ContratoAvrilSchema ).
El ContratoEmpresaSchema  (E0) se validó/mapea ahora en POST /iniciar/:uuid
(Flujo B, contrato traído de la API RAG).
checkVPSCapacity()  fue reemplazado por el VPS Scheduler (First Fit) +
capacity-guard.ts  compartido entre flujos.
El deploy remoto ya no usa SCP: usa tar-over-SSH (tarCopy ).
El producción, la validación de capacidad responde 503  con «Todos los servidores
alcanzaron su capacidad máxima».
API-005-DESPLIEGUE_Reporte_Entregable
1 / 16

Mejorar la API de despliegue en robustez, manejo de errores, validación, observabilidad y
respuesta al cliente, de modo que el proceso de crear una empresa agéntica sea más fiable
y trazable.
Trabajo realizado
1. Validación del contrato de parámetros contra schema E0
Problema original:
El endpoint POST /api/companies  validaba únicamente el formato de companyId  (una
expresión regular) y la presencia de plandeempresa . No validaba estructura de
mainAgent , departments , telegramToken  ni el nuevo formato de contrato E0. Cualquier
payload malformado podía provocar errores críticos en medio del aprovisionamiento.
Solución implementada:
Se creó el archivo src/schemas.ts  con esquemas Zod que cubren dos formatos:
El endpoint detecta automáticamente qué formato usar basándose en la presencia del
campo version . Si el payload no pasa la validación, la API responde inmediatamente con
400  y errores detallados, sin ejecutar ningún efecto secundario (no crea directorios, no
toca Docker, no modifica el sistema de archivos).
Archivos tocados:
Formato nuevo E0 (ContratoEmpresaSchema ): Valida la estructura completa del
contrato de parámetros:
version  (semver MAJOR.MINOR.PATCH)
metadata  con nombre, descripción, origen, modelo de negocio, industria, tags
subagentes  con id, nombre, rol, modelo_llm, prompt_sistema, skills
orquestador  con tipo_flujo, agente_entrada, agente_salida, flujo_pasos
limites  con topes de tokens, timeout, iteraciones, gasto
Formato legacy (LegacyCompanyRequestSchema ): Mantiene compatibilidad con el
formato anterior:
companyId  (3-64 chars, alfanumérico + guiones)
plandeempresa  (mínimo 10 caracteres)
mainAgent  con role, model opcional, priority, soul, skills, apiKey
departments  (cada uno con role y model opcional)
telegramToken  opcional
src/schemas.ts  — CREADO (138 líneas)
src/server.ts  — MODIFICADO, líneas 688-723
API-005-DESPLIEGUE_Reporte_Entregable
2 / 16

Funciones clave:
2. Manejo de fallos del despliegue
Problema original:
Existían 3 bloques de cleanup duplicados e inconsistentes con catches silenciosos
(.catch(() => {}) ). No se cerraban los puertos UFW abiertos durante el deploy. No había
verificación de capacidad del VPS antes de lanzar un contenedor, resultando en
contenedores OOM-killed.
Solución implementada:
2.1 Verificación de capacidad del VPS (checkVPSCapacity() )
Función que se ejecuta antes de crear cualquier deployment:
2.2 Cleanup centralizado (cleanupDeployment() )
Función única que reemplaza los 3 cleanups duplicados:
ContratoEmpresaSchema.safeParse()  — Valida y tipa el contrato E0
LegacyCompanyRequestSchema.safeParse()  — Valida el formato legacy
mapContratoToInternal()  — Convierte el formato E0 al formato interno
async function checkVPSCapacity(): Promise<{ ok: boolean; active: number; 
max: number; memoryAvailable: string }>
Consulta docker info --format '{{.MemTotal}}'  para obtener la memoria total del
VPS
Calcula el máximo de contenedores como floor(memTotalGB / 1GB)  (1GB por
instancia según INF-DOKER-002)
Cuenta instancias activas con docker ps --filter name=oc- --format
'{{.Names}}'
Si no hay capacidad, responde 503  con { error: "VPS at capacity", capacity:
{...} }
async function cleanupDeployment(
    deploymentId: string,
    companyBaseDir: string,
    projectName: string,
    port: number | null,
API-005-DESPLIEGUE_Reporte_Entregable
3 / 16

2.3 Errores diferenciados por tipo
Se implementaron respuestas HTTP específicas según el tipo de fallo:
Condición Código Ejemplo de respuesta
Payload inválido 400 { error: "Validation failed", errors: [{ 
field: "companyId", message: "..." }] }
VPS sin 
capacidad
503 { error: "VPS at capacity (8/8 containers)", 
capacity: { active: 8, max: 8 } }
Docker-up falla 500 (con 
cleanup)
{ error: "Docker launch failed: ...", status: 
"failed" }
Healthcheck 
timeout
503 (con 
cleanup)
{ error: "Container did not become healthy", 
status: "failed" }
Error general 500 (con 
cleanup)
{ error: error.message, status: "failed" }
Archivos tocados:
Funciones clave:
    containerLaunched: boolean
)
Si el contenedor fue lanzado: ejecuta docker-compose down --remove-orphans
Si hay puerto asignado: ejecuta sudo ufw delete allow <port>/tcp  (cierra firewall)
Limpieza física: ejecuta fs.rm(companyBaseDir, { recursive: true, force: true
})  para eliminar el directorio del agente (workspaces, config, docker-compose) y evitar
estado inconsistente en disco
Los errores de cada paso (docker-compose down , ufw delete , fs.rm ) se registran
individualmente con logDeployment()  en vez de tragarse silenciosamente (.catch(()
=> {})  → .catch(logDeployment) )
Registra en el log del deployment las acciones tomadas
src/server.ts  — MODIFICADO, líneas 426-468, 507-525
src/logger.ts  — MODIFICADO, catch silencioso reemplazado por console.error
(línea 33-35)
checkVPSCapacity()  — Verificación de recursos antes del deploy
cleanupDeployment()  — Limpieza centralizada con cierre de puertos y fs.rm  de
archivos físicos
API-005-DESPLIEGUE_Reporte_Entregable
4 / 16

3. Exposición del estado del despliegue al cliente
Problema original:
El endpoint POST /api/companies  era síncrono: el cliente enviaba la solicitud y esperaba
~20-30 segundos bloqueado mientras el servidor inyectaba ADN, generaba config, lanzaba
Docker y esperaba healthcheck. Si la conexión se caía durante ese tiempo, se perdía todo
sin posibilidad de consultar el estado.
Solución implementada:
3.1 Arquitectura asíncrona con polling
Se creó src/deployment-store.ts  que mantiene un mapa en memoria con los registros
de deployment:
El array logs[]  se alimenta mediante el método addLogEntry(id, entry)  que se invoca
desde el wrapper log()  definido dentro de provisionCompany()  — este wrapper llama
tanto a logDeployment()  (para persistencia a archivo y consola) como a
deployments.addLogEntry()  (para poblar el store en memoria y exponerlo vía API).
Flujo actual del endpoint POST /api/companies :
interface DeploymentRecord {
    id: string;                    // UUID
    companyId: string;
    status: 'pending' | 'provisioning' | 'ready' | 'failed';
    url?: string;
    error?: string;
    metrics?: { totalMs: number; phases: Record<string, number> };
    timestamps: { created: number; provisioning?: number; ready?: number; 
failed?: number; };
    logs: { phase: string; duration: number; level: string; message: 
string }[];
}
1. Validar payload con Zod → si falla, 400
2. Verificar capacidad VPS → si no hay, 503
3. Crear deployment en store con status "pending"
4. Responder 202 Accepted inmediatamente (sin await)
5. Disparar provisionCompany() en background
   - pending → provisioning (al iniciar)
   - provisioning → ready (al completar)
   - provisioning → failed (si hay error)
API-005-DESPLIEGUE_Reporte_Entregable
5 / 16

3.2 Endpoint de consulta de estado
Se creó GET /api/companies/:id  que acepta tanto deploymentId  como companyId :
Archivos tocados:
Clase clave:
4. Trazabilidad y logs de cada despliegue
Problema original:
Solo existían console.log  dispersos sin estructura, sin persistencia y sin relación con un
{
    "success": true,
    "deploymentId": "uuid",
    "companyId": "demo",
    "status": "ready",
    "url": "http://localhost:18890/#token=...",
    "error": null,
    "metrics": { "totalMs": 17573, "phases": {...} },
    "timestamps": { "created": 1719240000000, "provisioning": 
1719240005000, "ready": 1719240018000 },
    "logs": [
        { "phase": "start", "duration": 0, "level": "INFO", "message": 
"Starting provisioning for demo" },
        { "phase": "dna", "duration": 0, "level": "INFO", "message": 
"Injecting DNA into CEO workspace" },
        { "phase": "docker-up", "duration": 1200, "level": "INFO", 
"message": "Container launched" },
        { "phase": "healthcheck", "duration": 14000, "level": "INFO", 
"message": "Container is healthy" },
        { "phase": "complete", "duration": 17573, "level": "INFO", 
"message": "Launch complete: 17573ms" }
    ]
}
src/deployment-store.ts  — CREADO (68 líneas; +11 por addLogEntry )
src/server.ts  — MODIFICADO, líneas 688-754 (POST) y 838-850 (GET)
DeploymentStore  — Mapa en memoria con create() , get() , getByCompanyId() ,
update() , addLogEntry() , list()
API-005-DESPLIEGUE_Reporte_Entregable
6 / 16

deployment específico. Era imposible diagnosticar problemas posteriores porque no había
registros históricos.
Solución implementada:
Se creó src/logger.ts  con un logger estructurado que:
Ejemplo de log generado:
Actualización posterior — Logs en store en memoria (Brecha 4a):
Además del archivo, los logs se almacenan ahora también en el
DeploymentRecord.logs[]  mediante un wrapper local log()  dentro de
provisionCompany() . Este wrapper invoca tanto logDeployment()  (archivo + consola)
como deployments.addLogEntry()  (store en memoria). El wrapper evita tener que pasar
deploymentId  en cada llamada y garantiza que ambos destinos reciban la misma
Registra cada entrada con: timestamp , deploymentId , level , phase , message ,
duration
Soporta 3 niveles: INFO, WARN, ERROR
Persiste en data/deployments/<deploymentId>.log  en formato JSON Lines
Cada fase del provisioning (dna , config , compose-gen , docker-up , healthcheck ,
complete ) registra su duración
{"timestamp":"2026-06-
24T12:00:01.000Z","deploymentId":"uuid","level":"INFO","phase":"start","me
ssage":"Starting provisioning for demo"}
{"timestamp":"2026-06-
24T12:00:01.010Z","deploymentId":"uuid","level":"INFO","phase":"dna","mess
age":"Injecting DNA into CEO workspace"}
{"timestamp":"2026-06-
24T12:00:01.200Z","deploymentId":"uuid","level":"INFO","phase":"dna","mess
age":"DNA injection complete","duration":12}
{"timestamp":"2026-06-
24T12:00:03.000Z","deploymentId":"uuid","level":"INFO","phase":"config","m
essage":"Config + compose generated","duration":2000}
{"timestamp":"2026-06-
24T12:00:05.000Z","deploymentId":"uuid","level":"INFO","phase":"docker-
up","message":"Container launched","duration":1200}
{"timestamp":"2026-06-
24T12:00:19.000Z","deploymentId":"uuid","level":"INFO","phase":"healthchec
k","message":"Container is healthy","duration":14000}
{"timestamp":"2026-06-
24T12:00:19.010Z","deploymentId":"uuid","level":"INFO","phase":"complete",
"message":"Launch complete: 17573ms","duration":17573}
API-005-DESPLIEGUE_Reporte_Entregable
7 / 16

información. Se reemplazaron las 15 llamadas a logDeployment(deploymentId, ...)
dentro de provisionCompany()  por log(...) .
Actualización posterior — Fallback en escritura de log (Brecha 4b):
El catch {}  silencioso en writeDeploymentLog()  fue reemplazado por
console.error()  con la ruta del archivo y el mensaje de error, para que los fallos de
escritura a disco sean visibles en la consola del servidor.
Archivos tocados:
Funciones clave:
5. Respuesta de API enriquecida
Problema original:
La respuesta solo incluía { success, companyId, token, url, metrics } . No había
status, ni timestamps, ni departamentos, ni errores por campo.
Solución implementada:
Se definió un formato de respuesta unificado para todos los escenarios:
Respuesta éxito (202 Accepted):
Respuesta éxito (200 OK — consulta de estado):
src/logger.ts  — CREADO (61 líneas; +1 por console.error  en catch)
src/server.ts  — MODIFICADO, todas las fases de provisionCompany()  usan el
wrapper log()
logDeployment()  — Registro estructurado en consola + archivo
writeDeploymentLog()  — Persistencia a JSON Lines
consoleLog()  — Salida formateada en consola con colores por nivel
addLogEntry()  — Alimenta el store en memoria con cada log generado
{
    "success": true,
    "deploymentId": "uuid",
    "companyId": "demo",
    "status": "pending",
    "timestamps": { "created": 1719240000000 }
}
API-005-DESPLIEGUE_Reporte_Entregable
8 / 16

Respuesta error de validación:
Respuesta error de capacidad:
El frontend se actualizó para manejar todos estos formatos:
{
    "success": true,
    "deploymentId": "uuid",
    "companyId": "demo",
    "status": "ready",
    "url": "http://localhost:18890/#token=...",
    "error": null,
    "metrics": { "totalMs": 17573, "phases": { "dna": 12, "config": 2000, 
... } },
    "timestamps": { "created": ..., "provisioning": ..., "ready": ... },
    "logs": [
        { "phase": "start", "duration": 0, "level": "INFO", "message": 
"..." },
        { "phase": "healthcheck", "duration": 14000, "level": "INFO", 
"message": "Container is healthy" },
        ...
    ]
}
{
    "success": false,
    "error": "Validation failed",
    "errors": [
        { "field": "companyId", "message": "Company ID must be at least 3 
characters" },
        { "field": "mainAgent.role", "message": "Required" }
    ]
}
{
    "success": false,
    "error": "VPS at capacity (8/8 containers active)",
    "capacity": { "active": 8, "max": 8, "memoryAvailable": "15.6GB" }
}
API-005-DESPLIEGUE_Reporte_Entregable
9 / 16

Estado Visualización
pending "Queued" con animación de ladrillos
provisioning "Provisioning Cluster" con animación
ready URL + botón "Launch Dashboard"
failed Mensaje de error + lista de errores por campo
Validación Errores por campo listados bajo el mensaje principal
Archivos tocados:
Resumen de archivos
Archivo Acción Líneas Propósito
src/schemas.ts CREADO 138 Schemas Zod para 
validación de contrato E0 y 
legacy
src/deployment-store.ts CREADO 68 Store en memoria para 
deployments con 
addLogEntry()
src/logger.ts CREADO 61 Logger estructurado con 
persistencia a archivo + 
fallback visible
src/server.ts MODIFICADO +210, 
-100
Refactor a async, validación 
Zod, capacidad, cleanup con 
fs.rm  + errores visibles, 
wrapper log()  con doble 
destino (archivo + store), 
logs en GET response
frontend/src/app/page.tsx MODIFICADO +80, 
-20
Polling, renderizado de 
estados, errores por campo
package.json MODIFICADO +1 Add zod  dependency
page.tsx:42-46  — Tipo DeploymentResult  ampliado con success , deploymentId ,
status , url , companyId , errors
page.tsx:65-82  — Polling automático cada 3s cuando status no es ready  ni failed
page.tsx:311-367  — Renderizado de todos los estados:
src/server.ts  — MODIFICADO, respuesta de POST y nuevo GET
frontend/src/app/page.tsx  — MODIFICADO, polling + renderizado de estados
API-005-DESPLIEGUE_Reporte_Entregable
10 / 16

Criterios de aceptación
1. La API valida el contrato de parámetros contra el schema y
devuelve errores claros ante entradas inválidas
Cómo se implementó:
Se crearon ContratoEmpresaSchema  y LegacyCompanyRequestSchema  en
src/schemas.ts  usando Zod. El endpoint POST /api/companies  ejecuta safeParse()
antes de cualquier operación. Si falla, responde 400  con un array errors  donde cada
error tiene field  (ruta al campo) y message  (descripción del problema).
Cómo verificar:
Dónde está en el código:
2. Ante un fallo de despliegue, la API responde de forma
controlada y no deja recursos colgados ni estado inconsistente
(en coordinación con la limpieza de INF-DOKER-002)
Cómo se implementó:
Se creó cleanupDeployment()  en src/server.ts:497-526  que centraliza toda la
# Probar validación con payload inválido:
curl -s -X POST http://localhost:3000/api/companies \
  -H 'Content-Type: application/json' \
  -d '{"companyId":"ab"}'
# Debe responder:
# HTTP 400
# { "success": false, "error": "Validation failed",
#   "errors": [
#     {"field":"companyId","message":"Company ID must be at least 3 
characters"},
#     {"field":"plandeempresa","message":"Required"},
#     {"field":"mainAgent","message":"Required"}
#   ]}
src/schemas.ts:49-56  — Definición de ContratoEmpresaSchema
src/schemas.ts:71-80  — Definición de LegacyCompanyRequestSchema
src/server.ts:688-723  — Validación en el endpoint
API-005-DESPLIEGUE_Reporte_Entregable
11 / 16

limpieza: detiene contenedores Docker (docker-compose down --remove-orphans ), cierra
puertos UFW (ufw delete allow ) y elimina archivos físicos del agente
(fs.rm(companyBaseDir, { recursive, force }) ). Todos los errores de limpieza se
registran con logDeployment()  en lugar de tragarse silenciosamente. Se llama desde las 3
rutas de fallo. Además, checkVPSCapacity()  previene lanzamientos cuando el VPS no
tiene recursos. El script scripts/cleanup-orphans.sh  (mejorado previamente en INF-
DOKER-002) sirve como red de seguridad adicional.
Cómo verificar:
Dónde está en el código:
# Forzar un fallo temprano creando un deployment con nombre existente:
curl -s -X POST http://localhost:3000/api/companies ... (un payload 
inválido)
# → 400, sin tocar Docker
# Forzar fallo de Docker (ej: matar dockerd):
# → 503, cleanup ejecutado, deployment marcado como "failed"
# Verificar que no quedan contenedores huérfanos:
docker ps -a --filter "name=oc-" --format "{{.Names}} {{.Status}}"
# → Solo contenedores healthy/running
# Verificar que no quedan puertos abiertos:
sudo ufw status | grep 1889
# → No debe haber reglas huérfanas
# Verificar que no quedan archivos huérfanos:
ls data/agents/
# → Solo directorios de agentes healthy/activos
src/server.ts:426-448  — checkVPSCapacity()
src/server.ts:497-526  — cleanupDeployment()  con fs.rm , docker-compose
down  y ufw delete , todos con errores visibles
src/server.ts:691-692  — Cleanup en docker-up fail
src/server.ts:706  — Cleanup en healthcheck timeout
src/server.ts:738  — Cleanup en catch general
scripts/cleanup-orphans.sh  — Script semanal de limpieza (INF-DOKER-002)
API-005-DESPLIEGUE_Reporte_Entregable
12 / 16

3. El cliente puede conocer el estado de un despliegue (en
progreso/listo/fallido)
Cómo se implementó:
POST /api/companies  ahora responde 202 Accepted  inmediatamente con un
deploymentId  único. El cliente usa GET /api/companies/:deploymentId  para consultar
el estado. El frontend implementa polling automático cada 3 segundos. Los estados
disponibles son: pending  (en cola), provisioning  (en progreso), ready  (completado),
failed  (error).
Cómo verificar:
Dónde está en el código:
4. Cada despliegue queda registrado para diagnóstico
Cómo se implementó:
Se creó src/logger.ts  con un logger estructurado que persiste cada evento del
deployment en data/deployments/<deploymentId>.log  en formato JSON Lines. Cada
registro incluye: timestamp, deploymentId, nivel (INFO/WARN/ERROR), fase del proceso,
mensaje y duración. Las fases registradas son: start, dna, config, compose-gen, docker-up,
healthcheck, complete, provisioning (error), cleanup.
# 1. Crear empresa (respuesta inmediata):
curl -s -X POST http://localhost:3000/api/companies \
  -H 'Content-Type: application/json' \
  -d '{"companyId":"mi-empresa","plandeempresa":"Mi plan de negocio de 
prueba","mainAgent":{"role":"ceo"},"departments":[]}'
# → HTTP 202, { deploymentId: "uuid", status: "pending" }
# 2. Consultar estado (polling):
curl -s http://localhost:3000/api/companies/<deploymentId>
# → { status: "provisioning" } (durante el deploy)
# → { status: "ready", url: "http://..." } (al completar)
# → { status: "failed", error: "..." } (si falla)
src/deployment-store.ts  — Store con estados y timestamps
src/server.ts:736-753  — POST responde 202 con deploymentId
src/server.ts:759-784  — GET /api/companies/:id devuelve estado
src/server.ts:550-682  — provisionCompany()  actualiza el store en cada transición
frontend/src/app/page.tsx:65-82  — Polling cada 3s
API-005-DESPLIEGUE_Reporte_Entregable
13 / 16

Cómo verificar:
Dónde está en el código:
5. La respuesta de la API entrega los datos que requieren el
frontend y los dashboards
Cómo se implementó:
Se definieron formatos de respuesta estándar para todos los escenarios. El frontend se
actualizó con un tipo DeploymentResult  que cubre éxito, error y validación. El componente
de resultados renderiza 4 estados visuales distintos: cola (pending), progreso (provisioning),
listo (ready), y error (failed/validation). La respuesta incluye todos los datos necesarios:
deploymentId, companyId, status, url, timestamps, metrics, errors por campo. La respuesta
del GET /api/companies/:id  incluye ahora también el array logs  con el historial
# Después de crear una empresa, ver el log:
cat data/deployments/*.log | head -20
# → Debe mostrar líneas JSON con todas las fases
# Para un diagnóstico específico:
ls data/deployments/ | grep <deploymentId>.log
cat data/deployments/<deploymentId>.log
# → Secuencia completa del deployment con tiempos
# Ver logs también vía API:
curl -s http://localhost:3000/api/companies/<deploymentId> | python3 -m 
json.tool
# → Incluye array "logs" con cada fase registrada
src/logger.ts  — Logger con persistencia a archivo + console.error  en fallo de
escritura
src/deployment-store.ts:52-61  — addLogEntry()  para poblar logs[]  en el store
src/server.ts:627-630  — Wrapper log()  que envía a archivo + store
src/server.ts:634  — Log inicio
src/server.ts:643,651,655  — Log fase DNA con duración
src/server.ts:673  — Log fase config con duración
src/server.ts:681,685,686,688,690,695  — Log fase docker-up con duración
src/server.ts:699,702,705  — Log fase healthcheck con duración
src/server.ts:726  — Log completado con duración total
src/server.ts:737  — Log error
API-005-DESPLIEGUE_Reporte_Entregable
14 / 16

completo de fases del deployment, poblado en tiempo real por el wrapper log()  dentro de
provisionCompany() .
Cómo verificar:
Abrir el frontend en http://localhost:3001  y:
Dónde está en el código:
Notas adicionales
Paquetes instalados
Compatibilidad hacia atrás
Dependencias con otras tareas
1. Probar validación: Enviar formulario con companyId muy corto → ver errores por
campo en rojo
2. Probar deploy exitoso: Enviar formulario completo → ver animación de "Provisioning"
→ luego URL con botón "Launch Dashboard"
3. Probar polling: Observar que el botón cambia de "Initializing Cluster..." a "Launch
Dashboard" sin recargar la página
4. Probar fallo: Forzar un error (ejemplo: matar Docker) → ver mensaje de error detallado
frontend/src/app/page.tsx:42-46  — Tipo DeploymentResult
frontend/src/app/page.tsx:65-82  — Polling loop
frontend/src/app/page.tsx:311-367  — Renderizado de todos los estados
src/server.ts:806-812  — Respuesta 202 (pending)
src/server.ts:838-850  — Respuesta GET (todos los estados, incluyendo logs )
src/server.ts:766-771, 780-785  — Respuesta 400 (errores validación)
src/server.ts:792-797  — Respuesta 503 (capacidad)
zod@^4.4.3  — Validación de schemas con tipado TypeScript
El endpoint POST /api/agents  (legacy) se mantiene sin cambios
El endpoint POST /api/companies  acepta tanto el formato nuevo E0 (con version )
como el formato legacy
La respuesta del POST  cambió de síncrona a asíncrona (202 vs 200), pero el frontend
se actualizó para soportarlo
INF-DOKER-002-LAUNCH: El cleanup del deployment usa docker-compose down --
remove-orphans  (definido en INF-DOKER-002)
API-005-DESPLIEGUE_Reporte_Entregable
15 / 16

INF-DOKER-002-LAUNCH: El script scripts/cleanup-orphans.sh  sirve como red de
seguridad semanal
Los límites de memoria por contenedor (1GB) definidos en INF-DOKER-002 se usan
para calcular capacidad del VPS
API-005-DESPLIEGUE_Reporte_Entregable
16 / 16