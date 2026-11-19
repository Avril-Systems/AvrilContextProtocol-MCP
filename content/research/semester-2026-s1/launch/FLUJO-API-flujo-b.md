# FLUJO-API-flujo-b

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/FLUJO-API.pdf`  
**Emitted:** 2026-07  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Flujo B / Generate Opportunities; Lab comercial = Flujo A.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

FLUJO-API
FRONT-APP-003-FLUJOIDEA
Backend existente: LaunchOpenClaw (POST /iniciar/:uuid , POST
/api/companies , GET /api/companies/:id )
Nota de actualizacion: LaunchOpenClaw maneja dos flujos de entrada con contratos
exclusivos:
Mezclar contratos entre flujos produce un HTTP 400.
1. Vision General del Flujo (Flujo B — Banco de Ideas / RAG)
El flujo tiene 5 pasos:
Actores
Actor Responsabilidad Ejemplo
Usuario Describe su idea en texto libre "Quiero una empresa que 
ayude a startups a encontrar 
inversores"
Flujo A (Wizard/Dashboard): POST /api/companies  — recibe
ContratoAvrilSchema  (avril_wizard_v1 ), generado por el formulario del wizard.
Flujo B (Banco de Ideas / RAG): POST /iniciar/:uuid  — recibe el
ContratoEmpresaSchema  (E0) que el backend obtiene de la API de Avril RAG a
partir del UUID. Este documento describe este flujo.
1. El usuario escribe su idea en texto libre dentro del chat.
2. Avril interpreta la idea y la convierte en un ContratoEmpresaSchema (JSON valido).
3. Pantalla de confirmacion donde el usuario revisa, edita y valida la interpretacion antes
de desplegar.
4. POST /iniciar/:uuid con el UUID de la idea. El backend trae el contrato desde la API
RAG, lo valida y despliega. Retorna HTTP 202 con un deploymentId  y el despliegue
comienza en background.
5. Polling via GET /api/companies/:deploymentId  cada 3 segundos hasta que el status
sea ready  (empresa lista) o failed  (error).
FLUJO-API
1 / 17

Actor Responsabilidad Ejemplo
Avril / 
Frontend
Interpreta la idea, genera el 
ContratoEmpresaSchema, muestra 
confirmacion
Convierte texto a JSON valido
API 
Backend
Obtiene el contrato del RAG por UUID, lo 
valida y provisiona el contenedor Docker
POST /iniciar/:uuid  -> 202
Docker Ejecuta el contenedor OpenClaw con los 
agentes configurados
oc-mi_empresa  healthy
2. API Contract
2.1 POST /iniciar/:uuid — Crear empresa (Flujo B / RAG)
Crea y despliega una empresa agenteica a partir de una idea del Banco de Ideas. El uuid
identifica la idea; el backend obtiene el ContratoEmpresaSchema  desde la API de Avril
RAG, lo valida y despliega. La respuesta es asincrona: retorna inmediatamente con un
deploymentId  y el despliegue ocurre en background.
Request Body
El body puede incluir opcionalmente el token de Telegram; el contrato no se envía en el
body, se obtiene del RAG por UUID.
Respuestas adicionales del Flujo B
400 - UUID invalido
409 - Idea ya adquirida en el RAG
{
  "telegramToken": "opcional"
}
{ "success": false, "error": "Invalid UUID format" }
{
  "success": false,
  "error": "Idea no disponible",
  "code": "IDEA_NO_DISPONIBLE",
FLUJO-API
2 / 17

502 - Contrato del RAG no valido
2.1b POST /api/companies — Crear empresa (Flujo A / Wizard)
El Flujo A (formulario del Dashboard) envía el ContratoAvrilSchema  (avril_wizard_v1 )
directamente en el body. La respuesta es la misma (asincrona, HTTP 202 con
deploymentId ).
Request Body
El body debe cumplir el ContratoAvrilSchema :
El mapper mapContratoAvrilToInternal  deriva departamentos, scores y límites a partir
del perfil de riesgo y las horas del fundador.
Responses
202 - Accepted (despliegue iniciado)
  "action": "elegir_nueva_idea"
}
{
  "success": false,
  "error": "Invalid contract received from RAG",
  "errors": [ "...detalle zod..." ]
}
{
  "contrato_tipo": "avril_wizard_v1",
  "version": "1.0.0",
  "idea": { "nombre": "FitNudge AI", "idea_original": "...", "problema": 
"...", "cliente_objetivo": "...", "propuesta_valor": "...", 
"monetizacion": [...], "modelo_negocio": [...], "canales": [...], 
"nivel_automatizacion": "Alta", "perfil_riesgo": "balanced" },
  "fundador": { "nombre": "Ana", "mercados": [...], "idiomas": [...], 
"horas_semana": "10-20", "habilidades": [...] },
  "deploy": { "idioma_preferido": "es", "modelo_ceo": "nvidia/nemotron-3-
ultra-550b-a55b", "telegram_token": "opcional" }
}
FLUJO-API
3 / 17

400 - Validation Failed
503 - Sin capacidad (todos los servidores llenos)
Actualmente la capacidad se calcula con el VPS Scheduler (First Fit) cruzando el
conteo Docker vía SSH con los deploys pendientes en memoria, y usa GET
/api/contabo/status  para verificación de Contabo. Ya no se usa el mensaje antiguo
de "VPS at capacity" por RAM.
2.2 GET /api/companies/:id - Consultar estado
Permite hacer polling del estado del despliegue. Acepta tanto deploymentId  como
companyId .
Parametro: id  (string) - deploymentId o companyId
{
  "success": true,
  "deploymentId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "companyId": "mi_empresa",
  "status": "pending",
  "timestamps": { "created": 1720500000000 }
}
{
  "success": false,
  "error": "Validation failed",
  "errors": [
    { "field": "metadata.nombre", "message": "String must contain at least 
2 character(s)" },
    { "field": "subagentes.0.skills", "message": "Array must contain at 
least 1 element(s)" }
  ]
}
{
  "success": false,
  "error": "Todos los servidores alcanzaron su capacidad máxima. Intenta 
más tarde."
}
FLUJO-API
4 / 17

Responses
200 - Status del deployment
El campo success  indica si el deployment esta listo (status === 'ready' ).
Campos del response por status:
Campo pending provisioning ready failed
status "pending" "provisioning" "ready" "failed"
url null null "http://..." null
{
  "success": true,
  "deploymentId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "companyId": "mi_empresa",
  "status": "ready",
  "url": "http://192.168.1.100:18890/#token=mi_empresa_master_token",
  "error": null,
  "metrics": {
    "totalMs": 12500,
    "phases": {
      "dna": 13,
      "config": 850,
      "compose-gen": 45,
      "docker-up": 3200,
      "healthcheck": 8400
    }
  },
  "timestamps": {
    "created": 1720500000000,
    "provisioning": 1720500000100,
    "ready": 1720500125000
  },
  "logs": [
    { "phase": "dna", "duration": 13, "level": "INFO", "message": "DNA 
injection complete" },
    { "phase": "healthcheck", "duration": 8400, "level": "INFO", 
"message": "Container is healthy" }
  ]
}
FLUJO-API
5 / 17

Campo pending provisioning ready failed
error null null null "mensaje de 
error"
metrics null null { totalMs, 
phases }
null
logs [] []  o parcial Completo Completo hasta el 
fallo
404 - No encontrado
2.3 Fases del Provisioning
El backend ejecuta estas 5 fases en orden durante el provisioning:
Fase Que hace Tiempo 
tipico
dna Genera archivos DNA (IDENTITY.md, SOUL.md, 
AGENTS.md, TOOLS.md)
~13ms
config Genera openclaw.json con modelos, limites, permisos ~850ms
compose-gen Genera docker-compose.yml dinamico ~45ms
docker-up Ejecuta docker-compose up -d ~3.2s
healthcheck Espera a que el contenedor este healthy (hasta 180s) ~8.4s
3. ContratoEmpresaSchema - Referencia de Campos
Este schema corresponde al Flujo B y se valida en POST /iniciar/:uuid  con
ContratoEmpresaSchema  + mapContratoToInternal  en src/schemas.ts . (El Flujo A usa
ContratoAvrilSchema .)
Todos los schemas usan .strict() : campos no definidos son rechazados con error 400.
3.1 Raiz (ContratoEmpresaSchema )
{
  "success": false,
  "error": "Deployment not found: abc123"
}
FLUJO-API
6 / 17

Campo Tipo Requerido Validacion Desc
version string Si Regex 
^\d+\.\d+\.\d+$
Versi
contr
"1.1.0
metadata MetadataSchema Si Ver 3.2 Datos
identi
nego
contexto_empresa ContextoEmpresaSchema Si Ver 3.3 Conte
opera
subagentes SubagenteSchema[] Si min 1 elemento Lista 
agent
prime
CEO)
orquestador OrquestadorSchema Si Ver 3.5 Confi
de 
orque
limites LimitesSchema No Ver 3.6 Limite
consu
(usa 
si se 
_pipeline PipelineSchema No Ver 3.7 Meta
intern
pipeli
3.2 MetadataSchema
Campo Tipo Requerido Restricciones Descripcion
nombre string Si min 2, max 
100 chars
Nombre de la 
empresa. Se 
usa para 
generar 
companyId  
(lowercase, 
underscores)
descripcion string Si min 10, max 
500 chars
Descripcion del 
negocio
origen string Si min 1 char Fuente de la 
idea (ej: 
"frontend", URL)
FLUJO-API
7 / 17

Campo Tipo Requerido Restricciones Descripcion
modelo_negocio string No — Tipo de negocio 
(ej: "SaaS", 
"Freemium")
industria string No — Sector (ej: 
"Inteligencia 
Artificial")
fecha_creacion string 
(datetime)
No ISO 8601 Fecha de 
creacion
tags string[] No — Etiquetas (ej: 
["ventas", 
"agentic"])
problema string Si — Problema que 
resuelve la 
empresa
solucion string Si — Solucion que 
ofrece
idea_negocio string Si — Descripcion de 
la idea de 
negocio
cliente_objetivo string[] Si min 1 
elemento
Clientes objetivo
propuesta_valor string Si — Propuesta de 
valor
ventaja_competitiva string Si — Diferenciador
competidores string[] Si min 1 
elemento
Competidores
score_empresa_agentica number Si 0-100 Score de que 
tan "agentica" 
es la empresa
score_viabilidad number Si 0-100 Score de 
viabilidad
score_automatizacion number Si 0-100 Score de 
automatizacion
3.3 ContextoEmpresaSchema
FLUJO-API
8 / 17

Campo Tipo Requerido Descripcion
dominio string Si Dominio del conocimiento (ej: 
"Finanzas", "Salud")
modelo_operacion string Si Como opera (ej: "Fully Agentic", 
"Hybrid")
conceptos_clave string[] Si Conceptos principales del negocio
procesos_negocio string[] Si Procesos que automatizan los 
agentes
integraciones string[] Si Sistemas externos (ej: ["API REST", 
"Telegram"])
herramientas_openclaw string[] Si Herramientas disponibles (minimo: 
["OpenClaw"])
memoria_requerida string Si Tipo de memoria necesaria (ej: "Base 
de datos de clientes")
3.4 SubagenteSchema
Cada subagente representa un agente de IA en el cluster. El primero de la lista es el
CEO/orquestador.
Campo Tipo Requerido Descripcion
id string Si Identificador unico (ej: "ceo", 
"ventas", "marketing")
nombre string Si Nombre legible (ej: "Director 
de Ventas")
rol string Si Descripcion del rol (ej: 
"Gestionar ventas y CRM")
modelo_llm string No Modelo a usar (ej: 
"nvidia/nemotron-3-ultra-550b-
a55b")
prompt_sistema string No Instrucciones del sistema para 
este agente
objetivo string Si Objetivo especifico del agente
kpi_principal string Si Metrica principal de 
rendimiento
herramientas string[] Si Herramientas que puede usar
FLUJO-API
9 / 17

Campo Tipo Requerido Descripcion
agentes_colaboradores string[] Si IDs de agentes con los que 
colabora
skills SkillSchema[] Si min 1 elemento - Habilidades 
del agente
SkillSchema
Campo Tipo Requerido Descripcion
nombre string Si Nombre de la skill (ej: "Busqueda en paralelo")
descripcion string No Descripcion de la skill
parametros object No Parametros (objeto libre, puede ser {} )
3.5 OrquestadorSchema
Campo Tipo Requerido Restricciones Descripcion
tipo_flujo enum Si "secuencial" , 
"paralelo" , 
"condicional" , 
"mixto"
Tipo de 
orquestacion
agente_entrada string No ID de un subagente Por donde 
entra el flujo
agente_salida string No ID de un subagente Por donde sale 
el flujo
flujo_pasos string[] No — Pasos 
descriptivos del 
flujo
prompt_orquestador string No — Instrucciones 
para el 
orquestador
3.6 LimitesSchema (opcional)
Si se omite, el backend usa estos defaults:
FLUJO-API
10 / 17

Campo Tipo Requerido Restricciones Default
tope_tokens_total number (int) No min 1000 Sin limite
tope_tokens_por_agente number (int) No min 500 Sin limite
timeout_segundos number (int) No min 10 900 (15 min)
max_iteraciones number (int) No min 1 4
tope_gasto_usd number No min 0 Sin limite
3.7 PipelineSchema
Este campo es metadata interna del pipeline de procesamiento de contratos. El backend lo
acepta pero no lo usa para el despliegue.
4. Flujo de Estados del Backend
El backend transita por 4 estados durante el ciclo de vida de un deployment:
pending -> provisioning -> ready | failed
Detalle:
Timeouts
Componente Timeout Comportamiento
Healthcheck del 
contenedor
180 segundos Si no responde, status = 
failed
1. Se recibe la petición (POST /iniciar/:uuid  en Flujo B o POST /api/companies  en
Flujo A), se crea el deployment record con status pending  y se retorna HTTP 202
inmediatamente.
2. En background, provisionCompany()  cambia el status a provisioning  y ejecuta las
5 fases en orden: dna, config, compose-gen, docker-up, healthcheck.
3. Si todas las fases completan y el contenedor responde healthy, el status cambia a
ready  y se guarda la URL de acceso.
4. Si alguna fase falla (docker no arranca, healthcheck timeout de 180s, etc.), el status
cambia a failed  y se guarda el mensaje de error. El backend ejecuta cleanup
automatico (detiene el contenedor, libera el puerto, elimina archivos temporales).
FLUJO-API
11 / 17

Componente Timeout Comportamiento
Timeout del 
orquestador
Configurable via 
limites.timeout_segundos
Default 900s (15 min)
5. Estados de Error
5.1 Error de validacion (HTTP 400)
Causa: El ContratoEmpresaSchema no es valido. El backend devuelve la lista de campos
con error.
Response del backend:
5.2 Sin capacidad (HTTP 503)
Causa: El VPS no tiene suficiente memoria RAM libre (menos de 500MB).
Response del backend:
5.3 Despliegue fallido (status: failed  en polling)
{
  "success": false,
  "error": "Validation failed",
  "errors": [
    { "field": "metadata.nombre", "message": "String must contain at least 
2 character(s)" },
    { "field": "subagentes.0.skills", "message": "Array must contain at 
least 1 element(s)" }
  ]
}
{
  "success": false,
  "error": "VPS at capacity - 4 containers using 3.2GB of 4.0GB, only 
200MB free (need >=500MB)",
  "capacity": { "ok": false, "active": 4, "max": 4, "totalMemory": 
"4.0GB", "usedMemory": "3.2GB", "freeMemory": "200MB" }
}
FLUJO-API
12 / 17

Causa: El contenedor no pudo iniciar o no paso el healthcheck en 180 segundos. El campo
error  del response contiene el mensaje.
5.4 Deployment no encontrado (HTTP 404)
Causa: Se hizo polling con un deploymentId invalido. El store persiste en
data/deployments.json  y sobrevive reinicios del servidor.
Response del backend:
Resumen de errores
Error HTTP Causa
Validacion 400 Contrato con campos invalidos o faltantes
Sin capacidad 503 Todos los servidores del pool al límite (VPS 
Scheduler)
Despliegue 
fallido
200 (status: 
failed)
Contenedor no arranca o healthcheck timeout
No encontrado 404 deploymentId/companyId invalido
6. Casos Edge
6.1 Nombre de empresa duplicado
El companyId  se genera del metadata.nombre  (lowercase, underscores). Si ya existe un
contenedor con ese nombre (oc-{companyId} ), Docker lanzara un error y el deployment
quedara en status failed .
-->
6.1 Healthcheck timeout (180s)
El contenedor arranca pero el servicio OpenClaw no responde en 180 segundos. El
backend marca el deployment como failed  y ejecuta cleanup: detiene y elimina el
contenedor, libera el puerto, elimina archivos temporales del directorio de la empresa.
7. Payload Ejemplo
{ "success": false, "error": "Deployment not found: abc123" }
FLUJO-API
13 / 17

7.1 Request minimo valido
Todos los campos requeridos, sin opcionales:
{
  "version": "1.1.0",
  "metadata": {
    "nombre": "MiEmpresa",
    "descripcion": "Una empresa que resuelve problemas de productividad",
    "origen": "avril_chat",
    "problema": "Las empresas pierden tiempo en tareas repetitivas",
    "solucion": "Automatizacion inteligente con agentes de IA",
    "idea_negocio": "Automatizar procesos empresariales con IA",
    "cliente_objetivo": ["Pymes"],
    "propuesta_valor": "Ahorro de tiempo y reduccion de errores",
    "ventaja_competitiva": "Agentes autonomos que aprenden del contexto",
    "competidores": ["Zapier", "Make"],
    "score_empresa_agentica": 80,
    "score_viabilidad": 75,
    "score_automatizacion": 85
  },
  "contexto_empresa": {
    "dominio": "Automatizacion",
    "modelo_operacion": "Fully Agentic",
    "conceptos_clave": ["Automatizacion", "Agentes IA"],
    "procesos_negocio": ["Ejecucion de tareas repetitivas"],
    "integraciones": ["API REST"],
    "herramientas_openclaw": ["OpenClaw"],
    "memoria_requerida": "Base de conocimiento de procesos"
  },
  "subagentes": [
    {
      "id": "ceo",
      "nombre": "CEO",
      "rol": "Orquestar y coordinar",
      "objetivo": "Gestionar la empresa y coordinar agentes",
      "kpi_principal": "Eficiencia operativa",
      "herramientas": ["OpenClaw"],
      "agentes_colaboradores": [],
      "skills": [
        { "nombre": "Orquestacion", "descripcion": "Coordinar tareas entre 
agentes" }
      ]
FLUJO-API
14 / 17

7.2 Request completo con opcionales
Incluye limites, tags, scores detallados, orquestador completo, y multiples agentes:
    }
  ],
  "orquestador": {
    "tipo_flujo": "secuencial"
  }
}
{
  "version": "1.1.0",
  "metadata": {
    "nombre": "AnySearch",
    "descripcion": "Herramienta de busqueda para agentes de IA, 
proporcionando informacion filtrada, desduplicada y estructurada de 
fuentes confiables",
    "origen": "avril_chat",
    "modelo_negocio": "Freemium",
    "industria": "Inteligencia Artificial",
    "fecha_creacion": "2026-07-12T00:00:00Z",
    "tags": ["busqueda", "agentes_ia", "agentic"],
    "problema": "Los agentes de IA requieren informacion precisa y 
confiable para producir resultados fiables",
    "solucion": "AnySearch proporciona informacion filtrada, desduplicada 
y estructurada de fuentes confiables",
    "idea_negocio": "Ofrecer una herramienta de busqueda para agentes de 
IA que mejore la calidad de la informacion que reciben",
    "cliente_objetivo": ["Desarrolladores de agentes de IA", "Empresas de 
tecnologia"],
    "propuesta_valor": "Mejorar la precision y confiabilidad de los 
resultados de los agentes de IA",
    "ventaja_competitiva": "Informacion filtrada, desduplicada y 
estructurada de fuentes confiables",
    "competidores": ["Google", "Bing"],
    "score_empresa_agentica": 80,
    "score_viabilidad": 90,
    "score_automatizacion": 85
  },
  "contexto_empresa": {
    "dominio": "Inteligencia Artificial",
    "modelo_operacion": "Fully Agentic",
FLUJO-API
15 / 17

    "conceptos_clave": ["Busqueda", "Informacion estructurada", "Agentes 
de IA"],
    "procesos_negocio": ["Busqueda en paralelo", "Filtrado de 
informacion", "Desduplicacion"],
    "integraciones": ["API de busqueda", "Conexiones a fuentes de 
informacion"],
    "herramientas_openclaw": ["AnySearch", "OpenClaw"],
    "memoria_requerida": "Base de datos de fuentes de informacion 
confiables"
  },
  "subagentes": [
    {
      "id": "search_agent",
      "nombre": "Agente de busqueda",
      "rol": "Realizar busquedas en paralelo",
      "modelo_llm": "nvidia/nemotron-3-ultra-550b-a55b",
      "prompt_sistema": "Realizar busquedas en fuentes confiables",
      "objetivo": "Proporcionar informacion precisa y confiable",
      "kpi_principal": "Precision de los resultados",
      "herramientas": ["AnySearch", "API de busqueda"],
      "agentes_colaboradores": ["filter_agent"],
      "skills": [
        {
          "nombre": "Busqueda en paralelo",
          "descripcion": "Realizar busquedas en varias fuentes al mismo 
tiempo",
          "parametros": {}
        }
      ]
    },
    {
      "id": "filter_agent",
      "nombre": "Agente de filtrado",
      "rol": "Filtrar y desduplicar informacion",
      "modelo_llm": "nvidia/nemotron-3-ultra-550b-a55b",
      "prompt_sistema": "Filtrar y desduplicar informacion",
      "objetivo": "Proporcionar informacion estructurada y precisa",
      "kpi_principal": "Calidad de la informacion",
      "herramientas": ["AnySearch", "Algoritmos de filtrado"],
      "agentes_colaboradores": ["search_agent"],
      "skills": [
        {
          "nombre": "Filtrado de informacion",
FLUJO-API
16 / 17

          "descripcion": "Filtrar informacion irrelevante",
          "parametros": {}
        }
      ]
    }
  ],
  "orquestador": {
    "tipo_flujo": "secuencial",
    "agente_entrada": "search_agent",
    "agente_salida": "filter_agent",
    "flujo_pasos": [
      "Busqueda en paralelo",
      "Filtrado y desduplicacion de informacion"
    ],
    "prompt_orquestador": "Realizar busquedas en paralelo y filtrar 
informacion"
  },
  "limites": {
    "tope_tokens_total": 10000,
    "tope_tokens_por_agente": 5000,
    "timeout_segundos": 60,
    "max_iteraciones": 10,
    "tope_gasto_usd": 1000.0
  }
}
FLUJO-API
17 / 17