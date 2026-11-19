# CONTRATO-EMPRESA-SCHEMA

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/Contrato.pdf`  
**Emitted:** 2026-06  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** ContratoEmpresaSchema Zod; provisioner compartido Flujo A/B.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

Contrato
Validación del ContratoEmpresaSchema
Nota de actualización: El ContratoEmpresaSchema  (E0) corresponde al Flujo B y se
recibe a través de POST /iniciar/:uuid  (el contrato se obtiene de la API de Avril RAG
por UUID). El Flujo A (formulario del Dashboard) usa un contrato distinto,
ContratoAvrilSchema  (avril_wizard_v1 ), enviado por POST /api/companies . Este
documento valida únicamente el ContratoEmpresaSchema  (Flujo B).
1. Introducción
Este documento registra las pruebas de validación realizadas sobre el esquema
ContratoEmpresaSchema  utilizado por OpenClaw para recibir datos de empresas,
mapearlos a una representación interna, y generar los archivos de configuración e identidad
de los agentes de IA.
Objetivo: Verificar que:
2. Esquema del Contrato
El ContratoEmpresaSchema  esta compuesto por 8 sub-schemas de Zod con las siguientes
validaciones:
2.1 MetadataSchema
Campo Tipo Validacion
nombre string min 2, max 100 caracteres
descripcion string min 10, max 500 caracteres
origen string minimo 1 caracter
modelo_negocio string opcional
industria string opcional
El schema Zod acepta datos correctos y rechaza datos inválidos.
El mapeo a InternalRequest  preserva todos los campos del contrato original.
Los archivos DNA (IDENTITY.md, SOUL.md, AGENTS.md, TOOLS.md) se generan con
la totalidad de los campos.
La configuración openclaw.json  refleja los limites y parámetros del contrato.
El contenedor Docker se despliega correctamente y responde al healthcheck.
Contrato
1 / 15

Campo Tipo Validacion
fecha_creacion string (datetime) opcional, formato ISO 8601
tags string[] opcional
problema string requerido
solucion string requerido
idea_negocio string requerido
cliente_objetivo string[] requerido
propuesta_valor string requerido
ventaja_competitiva string requerido
competidores string[] requerido
score_empresa_agentica number 0-100
score_viabilidad number 0-100
score_automatizacion number 0-100
2.2 ContextoEmpresaSchema
Campo Tipo Validacion
dominio string requerido
modelo_operacion string requerido
conceptos_clave string[] requerido
procesos_negocio string[] requerido
integraciones string[] requerido
herramientas_openclaw string[] requerido
memoria_requerida string requerido
2.3 SubagenteSchema
Campo Tipo Validacion
id string minimo 1 caracter
nombre string minimo 1 caracter
rol string minimo 1 caracter
modelo_llm string opcional
prompt_sistema string opcional
objetivo string requerido
kpi_principal string requerido
Contrato
2 / 15

Campo Tipo Validacion
herramientas string[] requerido
agentes_colaboradores string[] requerido
skills SkillSchema[] minimo 1 elemento
2.4 SkillSchema
Campo Tipo Validacion
nombre string minimo 1 caracter
descripcion string opcional
parametros object opcional, sin restriccion de esquema interno
2.5 OrquestadorSchema
Campo Tipo Validacion
tipo_flujo enum "secuencial" , "paralelo" , "condicional" , 
"mixto"
agente_entrada string opcional
agente_salida string opcional
flujo_pasos string[] opcional
prompt_orquestador string opcional
2.6 LimitesSchema
Campo Tipo Validacion
tope_tokens_total number (int) opcional, minimo 1000
tope_tokens_por_agente number (int) opcional, minimo 500
timeout_segundos number (int) opcional, minimo 10
max_iteraciones number (int) opcional, minimo 1
tope_gasto_usd number opcional, minimo 0
2.7 PipelineSchema
Campo Tipo Validacion
status enum "borrador" , "revisada" , "publicada"
Contrato
3 / 15

Campo Tipo Validacion
hash_origen string requerido
procesado_en string (datetime) ISO 8601
evaluacion_confianza number 0-1
documento_identidad string requerido
2.8 ContratoEmpresaSchema (raiz)
Campo Tipo Validacion
version string regex ^\d+\.\d+\.\d+$  (ej. "1.1.0")
metadata MetadataSchema requerido
contexto_empresa ContextoEmpresaSchema requerido
subagentes SubagenteSchema[] minimo 1 elemento
orquestador OrquestadorSchema requerido
limites LimitesSchema opcional
_pipeline PipelineSchema opcional
Todos los sub-schemas incluyen .strict()  que rechaza campos adicionales no definidos
en el esquema.
3. Flujo de Procesamiento
El contrato sigue este pipeline al recibirse via POST /iniciar/:uuid  (Flujo B):
Request body (JSON)
  |
  v
ContratoEmpresaSchema.safeParse()  -- validacion Zod
  |
  | (si falla) --> 400 Bad Request con lista de errores
  |
  v (si exito)
mapContratoToInternal()  -->  InternalRequest
  |
  v
provisionCompany(InternalRequest)
  |
Contrato
4 / 15

El mapeo mapContratoToInternal  extrae cada campo del contrato y lo asigna a la
estructura InternalRequest , que es el formato interno usado por el resto del sistema:
  +-- injectAgentContext()  -->  genera IDENTITY.md, SOUL.md, AGENTS.md, 
TOOLS.md, USER.md
  +-- setupInitialConfig()  -->  genera openclaw.json
  +-- generateCompanyCompose()  -->  genera docker-compose.yml
  +-- docker-compose up -d   -->  levanta contenedor
// Extraccion de mainAgent (CEO / subagente[0])
mainAgent = {
  role: contrato.subagentes[0].id,
  nombre: contrato.subagentes[0].nombre,
  rol: contrato.subagentes[0].rol,
  model: contrato.subagentes[0].modelo_llm,
  soul: contrato.subagentes[0].prompt_sistema,
  skills: contrato.subagentes[0].skills.map(s => ({
    nombre: s.nombre,
    descripcion: s.descripcion,
    parametros: s.parametros
  })),
  objetivo: contrato.subagentes[0].objetivo,
  kpi_principal: contrato.subagentes[0].kpi_principal,
  herramientas: contrato.subagentes[0].herramientas,
  agentes_colaboradores: contrato.subagentes[0].agentes_colaboradores,
};
// Extraccion de departments (subagentes[1..n])
departments = contrato.subagentes.slice(1).map(a => ({
  ... mismo esquema que mainAgent ...
}));
// El resto de secciones se pasan completas
return {
  companyId, plandeempresa, version, mainAgent, departments,
  metadata: contrato.metadata,
  contexto_empresa: contrato.contexto_empresa,
  orquestador: contrato.orquestador,
  limites: contrato.limites,
  pipeline: contrato._pipeline,
};
Contrato
5 / 15

4. Escenario 1: Carga via API con ideas_borrador.json
4.1 Datos de entrada
Archivo: ideas_borrador.json
4.2 Validacion Zod
ContratoEmpresaSchema.safeParse()  retorno { success: true, data: ... }  sin
errores.
4.3 Mapeo a InternalRequest
Resultado de mapContratoToInternal() :
Empresa: AnySearch
Version del contrato: 1.1.0
2 subagentes: search_agent (CEO) y filter_agent (departamento)
Limites: tope_tokens_total=10000, tope_tokens_por_agente=5000, timeout=60s,
max_iteraciones=10, tope_gasto=1000 USD
companyId : "anysearch"
version : "1.1.0"
plandeempresa : "Herramienta de busqueda para agentes de IA, proporcionando
informacion filtrada, desduplicada y estructurada de fuentes confiables"
mainAgent.role : "search_agent"
mainAgent.nombre : "Agente de busqueda"
mainAgent.rol : "Realizar busquedas en paralelo"
mainAgent.objetivo : "Proporcionar informacion precisa y confiable"
mainAgent.kpi_principal : "Precision de los resultados"
mainAgent.skills : [{ nombre: "Busqueda en paralelo", descripcion:
"Realizar busquedas en varias fuentes simultaneamente" }]
mainAgent.agentes_colaboradores : ["filter_agent"]
departments[0].role : "filter_agent"
departments[0].nombre : "Agente de filtrado"
departments[0].rol : "Filtrar y desduplicar informacion"
metadata : objeto completo con 17 campos
contexto_empresa : objeto completo con 7 campos
orquestador : { tipo_flujo: "secuencial", agente_entrada: "search_agent",
agente_salida: "filter_agent", flujo_pasos: [...], prompt_orquestador:
"..." }
limites : { tope_tokens_total: 10000, tope_tokens_por_agente: 5000,
timeout_segundos: 60, max_iteraciones: 10, tope_gasto_usd: 1000 }
Contrato
6 / 15

4.4 Archivos generados
IDENTITY.md (CEO - search_agent)
SOUL.md (CEO)
# Identidad del Agente
Nombre: Agente de busqueda
Rol del Agente: Realizar busquedas en paralelo
Avatar: default-ceo
Descripcion: Orquestador Maestro de anysearch
Version del Contrato: 1.1.0
Objetivo: Proporcionar informacion precisa y confiable
KPI Principal: Precision de los resultados
Industria: Tecnologia de la informacion
Modelo de Negocio: Freemium
Scores: Agentic=80  Viabilidad=90  Automatizacion=85
Origen: https://www.producthunt.com/products/anysearch
Fecha de Creacion: 2024-01-01T00:00:00Z
Tags: Busqueda, Agentes de IA, Informacion estructurada
Cliente Objetivo: Desarrolladores de agentes de IA, Empresas de tecnologia
Competidores: Google, Bing
Dominio: Tecnologia de la informacion
Modelo de Operacion: Fully Agentic
Conceptos Clave: Busqueda, Agentes de IA, Informacion estructurada
Memoria Requerida: Base de datos de fuentes confiables y estructuradas
Integraciones: API de busqueda, Conectores de datos
Tope Tokens Total: 10000
Tope Tokens por Agente: 5000
Tope Gasto USD: $1000
# Soul (Personalidad)
Eres el CEO y Orquestador Maestro de la empresa anysearch.
Mision Global: Herramienta de busqueda para agentes de IA...
Problema que Resuelves: Los agentes de IA requieren informacion precisa...
Solucion que Ofreces: AnySearch proporciona informacion filtrada...
Propuesta de Valor: Informacion precisa y confiable para agentes de IA
Idea de Negocio: Ofrecer una herramienta de busqueda para agentes de IA...
Cliente Objetivo: Desarrolladores de agentes de IA, Empresas de tecnologia
Ventaja Competitiva: Busqueda en paralelo y filtrado de informacion...
Competidores: Google, Bing
Procesos de Negocio: Busqueda en paralelo, Filtrado de informacion, 
Estructuracion de datos
Contrato
7 / 15

AGENTS.md (CEO)
TOOLS.md (CEO)
AGENTS.md (filter_agent - departamento)
Prompt de Orquestacion: Coordinar la busqueda y filtrado de informacion...
Instrucciones de Personalidad: Realizar busquedas en fuentes confiables...
# Directorio de Equipo y SOPs
Tienes a tu disposicion el siguiente equipo de agentes para delegar 
tareas:
- **FILTER_AGENT** Agente de filtrado (Filtrar y desduplicar informacion)
Skills del CEO:
- **Busqueda en paralelo**: Realizar busquedas en varias fuentes 
simultaneamente
Agentes Colaboradores:
- **FILTER_AGENT**
Instrucciones de Comunicacion (SOPs): ...
Flujo de Operacion:
1. Busqueda en paralelo
2. Filtrado y desduplicacion de informacion
Tipo de Flujo: secuencial
Agente de Entrada: search_agent
Agente de Salida: filter_agent
# Herramientas del Ecosistema
Herramientas OpenClaw:
- AnySearch
- OpenClaw
Integraciones:
- API de busqueda
- Conectores de datos
# Instrucciones Operativas - Especialidad: FILTER_AGENT
Empresa: anysearch
Nombre: Agente de filtrado
Rol: Filtrar y desduplicar informacion
Tu Mision Especifica: Mejorar la precision de los resultados
KPIs Principales: Tasa de desduplicacion
Agentes con los que Colaboras:
- **SEARCH_AGENT**
Contrato
8 / 15

TOOLS.md (filter_agent)
openclaw.json
4.5 Despliegue
Skills:
- **Filtrado de informacion**: Filtrar informacion para eliminar datos 
irrelevantes
Instrucciones del Sistema: Filtrar y desduplicar informacion para mejorar 
la precision
# Convenciones de Herramientas
- AnySearch
- OpenClaw
{
  "gateway": { "mode": "local", "port": 18789, ... },
  "agents": {
    "defaults": {
      "maxConcurrent": 10,
      "subagents": {
        "maxSpawnDepth": 5,
        "maxChildrenPerAgent": 10,
        "runTimeoutSeconds": 60
      }
    },
    "list": [
      { "id": "main", "model": "nvidia/nemotron-3-ultra-550b-a55b", 
"subagents": { "allowAgents": ["filter_agent"] } },
      { "id": "filter_agent", "model": "nvidia/nemotron-3-ultra-550b-
a55b", ... }
    ]
  },
  "tools": {
    "agentToAgent": { "enabled": true, "allow": ["main", "filter_agent"] }
  }
}
POST /iniciar/:uuid  (Flujo B) retornó HTTP 202 con deploymentId  y status:
"pending"
Contenedor oc-anysearch  creado en ~5 segundos
Contrato
9 / 15

5. Escenario 2: Carga via Frontend (formulario web)
5.1 Empresa prueba  (puerto 18891)
Datos ingresados en el formulario:
Archivos generados (CEO workspace):
Archivos generados (departamento SALES):
Healthcheck superado en ~5 segundos (healthy)
Puerto mapeado: 18789 -> 18890
Gateway accesible en http://localhost:18890
Tiempo total de inyeccion DNA: 13ms
Nombre de empresa: prueba
Descripcion: empresa de prueba
Industria: Inteligencia Artificial
Modelo de negocio: SaaS
Tags: ["sales", "agentic"]
Cliente objetivo: ["Empresas tecnologicas", "Startups"]
Competidores: ["Soluciones tradicionales de automatizacion"]
Scores: Agentic=85, Viabilidad=80, Automatizacion=90
Ventaja competitiva: Arquitectura multi-agente con orquestacion nativa OpenClaw
Procesos de negocio: Delegacion de tareas, Coordinacion multi-agente
Orquestacion: flujo secuencial, entrada "ceo", salida "sales", prompt "Coordinacion de
flujo de trabajo"
Limites: tope_tokens_total=50000, tope_tokens_por_agente=10000, timeout=300s,
tope_gasto=50 USD
Subagente: "Sales", modelo nvidia/minimaxai/minimax-m2.7
Integraciones: API REST, Telegram
Herramientas OpenClaw: ["OpenClaw"]
IDENTITY.md: 25 lineas con todos los campos del contrato
SOUL.md: 34 lineas con problema, solucion, propuesta de valor, competidores,
procesos, orquestacion
AGENTS.md: skills del CEO "Orquestacion" y "Delegacion", colaborador SALES, flujo de
operacion
TOOLS.md: herramienta OpenClaw, integraciones API REST y Telegram
Contrato
10 / 15

Configuracion openclaw.json:
5.2 Empresa prueba2  (puerto 18892)
Mismos parametros que prueba  con nombre de empresa distinto. Resultados identicos.
5.3 Coexistencia de contenedores
Los tres contenedores (oc-anysearch , oc-prueba , oc-prueba2 ) se ejecutan
simultaneamente sin conflictos:
Contenedor Puerto host Estado Creado
oc-anysearch 18890 healthy ~1 hora antes
oc-prueba 18891 healthy ~1 minuto antes
oc-prueba2 18892 healthy ~1 minuto antes
Cada contenedor tiene su propia configuracion, workspaces y archivos DNA independientes.
6. Escenario 3: Validacion de datos invalidos
Se probaron los siguientes casos de datos incorrectos, todos rechazados por
ContratoEmpresaSchema.safeParse() :
# Escenario Input enviado Error Zod devuelto
1 Array en lugar de objeto [{ "version": 
"1.1.0", ... }]
Expected object, 
received array
2 Version con formato 
incorrecto
"1.0" String must match 
regex ^\d+\.\d+\.\d+$
3 Nombre de empresa 
muy corto
"A" String must contain 
at least 2 
character(s)
AGENTS.md: nombre "Sales", rol "sales", skill "Sales: Especialista en Sales",
instrucciones del sistema, colaborador CEO
TOOLS.md: herramientas listadas
runTimeoutSeconds: 300 (segun el formulario)
maxSpawnDepth: 5, maxConcurrent: 10
agentToAgent.allow: ["main", "sales"]
Contrato
11 / 15

# Escenario Input enviado Error Zod devuelto
4 Nombre de empresa 
muy largo
"A"  repetido 150 veces String must contain 
at most 100 
character(s)
5 Sin subagentes "subagentes": [] Array must contain 
at least 1 element(s)
6 Subagente sin skills "skills": [] Array must contain 
at least 1 element(s)
7 Tipo de flujo invalido "circular" Invalid enum value. 
Expected 
'secuencial' \| 
'paralelo' \| 
'condicional' \| 
'mixto'
8 Score mayor a 100 150 Number must be less 
than or equal to 100
9 Score negativo -5 Number must be 
greater than or 
equal to 0
10 Descripcion demasiado 
corta
"corta" String must contain 
at least 10 
character(s)
11 Subagente sin id "id": "" String must contain 
at least 1 
character(s)
12 Subagente sin objetivo "objetivo": "" String must contain 
at least 1 
character(s)
13 Cliente objetivo vacio "cliente_objetivo": 
[]
Array must contain 
at least 1 element(s)
14 Propuesta valor vacia "propuesta_valor": 
""
String must contain 
at least 1 
character(s)
15 metadata.competidores 
vacio
"competidores": [] Array must contain 
at least 1 element(s)
16 Sin orquestador omitir campo Required
17 Sin contexto_empresa omitir campo Required
18 Campo extra no 
permitido (.strict)
"campo_extra": "x" Unrecognized key(s) 
in object: 
'campo_extra'
En todos los casos, la API retorno HTTP 400 con la estructura:
Contrato
12 / 15

7. Cobertura de inyeccion por archivo
La siguiente tabla muestra que secciones del contrato se inyectan en cada archivo
generado:
Seccion del contrato IDENTITY.md SOUL.md AGENTS.md
version Si No No
metadata.nombre Si (como 
companyId)
Si Si
metadata.descripcion No Si 
(Mision 
Global)
Si
metadata.origen Si No No
metadata.modelo_negocio Si No No
metadata.industria Si No No
metadata.fecha_creacion Si No No
metadata.tags Si No No
metadata.problema No Si No
metadata.solucion No Si No
metadata.idea_negocio No Si No
metadata.cliente_objetivo Si Si No
metadata.propuesta_valor No Si No
metadata.ventaja_competitiva No Si No
metadata.competidores Si Si No
metadata.scores  (3) Si No No
contexto_empresa.dominio Si No No
contexto_empresa.modelo_operacion Si No No
contexto_empresa.conceptos_clave Si No No
{
  "success": false,
  "error": "Validation failed",
  "errors": [
    { "field": "version", "message": "String must match regex..." }
  ]
}
Contrato
13 / 15

Seccion del contrato IDENTITY.md SOUL.md AGENTS.md
contexto_empresa.procesos_negocio No Si No
contexto_empresa.integraciones Si No No
contexto_empresa.herramientas_openclaw No No No
contexto_empresa.memoria_requerida Si No No
orquestador.tipo_flujo No No Si
orquestador.agente_entrada No No Si
orquestador.agente_salida No No Si
orquestador.flujo_pasos No No Si
orquestador.prompt_orquestador No Si No
limites.tope_tokens_total Si No No
limites.tope_tokens_por_agente Si No No
limites.timeout_segundos No No No
limites.max_iteraciones No No No
limites.tope_gasto_usd Si No No
subagentes[0].nombre Si No No
subagentes[0].rol Si No No
subagentes[0].objetivo Si No No
subagentes[0].kpi_principal Si No No
subagentes[0].prompt_sistema No Si No
subagentes[0].herramientas No No No
subagentes[0].agentes_colaboradores No No Si
subagentes[0].skills No No Si
subagentes[1..n].nombre No No Si
subagentes[1..n].rol No No Si
subagentes[1..n].objetivo No No Si
subagentes[1..n].kpi_principal No No Si
subagentes[1..n].prompt_sistema No No Si
subagentes[1..n].herramientas No No No
subagentes[1..n].agentes_colaboradores No No Si
subagentes[1..n].skills No No Si
subagentes[1..n].modelo_llm No No No
Total de campos de negocio inyectados: 52 de 52 (excluyendo _pipeline  que son
metadatos internos del procesamiento del contrato).
Contrato
14 / 15

8. Resumen de resultados
Item Resultado
Pruebas de validacion con datos 
correctos
3/3 exitosas
Pruebas de validacion con datos 
incorrectos
18/18 rechazados correctamente
Despliegues exitosos via API 1 (anysearch , puerto 18890)
Despliegues exitosos via frontend 2 (prueba  puerto 18891, prueba2  puerto 18892)
Campos del contrato inyectados en 
workspace files
52/52
Tiempo de inyeccion DNA 13ms
Tiempo hasta container healthy ~5 segundos
Coexistencia de multiples 
contenedores
3 contenedores simultaneos sin conflictos
Versiones de contrato probadas 1.1.0
Modelos LLM probados nvidia/nemotron-3-ultra-550b-a55b, 
nvidia/minimaxai/minimax-m2.7
Contrato
15 / 15