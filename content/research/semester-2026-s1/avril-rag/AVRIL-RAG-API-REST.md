# AVRIL-RAG-API-REST

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/avril-rag/API.pdf`  
**Emitted:** 2026-07  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** FastAPI JWT RS256; integración Launch cliente.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

API REST — Documentación de Endpoints FastAPI
Versión: 2.3.0
Framework: FastAPI 0.139.2 + Uvicorn 0.51.0
Autenticación: JWT RS256 + Whitelist de IPs
Servidor: Supabase PostgreSQL + pgvector
TABLA DE CONTENIDOS
VISIÓN GENERAL
El proyecto incluye un servidor API construido con FastAPI que actúa como puente entre la base de datos Supabase y
aplicaciones frontend externas (ej. dashboards en Vercel, integración con Launch).
El servidor expone 4 endpoints distribuidos en 2 routers:
Flujo de Datos
1. Visión General
2. Arquitectura del Servidor
3. Estructura de Archivos
4. Schemas Pydantic
5. Endpoints Públicos
6. Endpoints Internos (Protegidos)
7. Autenticación JWT RS256
8. Middleware de IPs
9. CORS
10. Configuración
11. Ejecución
12. Integración con Launch
Router público (src/api/routers/public.py ): 2 endpoints sin autenticación
Router interno (src/api/routers/internal.py ): 2 endpoints protegidos con JWT + IP whitelist
┌─────────────────────────────────────────────────────────┐
│  src/api/server.py (FastAPI app)                        │
│                                                         │
│  ├── CORS Middleware                                    │
│  ├── Cliente Supabase (psycopg2 directo)                │
│  └── JWT Validator (RS256)                              │
│                                                         │
│  Routers:                                               │
│  ├── /api/blueprints/ (public.py)     — 2 endpoints     │
│  └── /api/blueprints/ (internal.py)   — 2 endpoints     │
│                                                         │
└─────────────────┬───────────────────────────────────────┘
                  │
                  ▼
         Supabase PostgreSQL
         (tabla: ideas_negocio)

ARQUITECTURA DEL SERVIDOR
Componentes Principales
Componente Archivo Propósito
App FastAPI server.py Inicializa FastAPI, middleware, CORS
Schemas schemas.py Modelos Pydantic para request/response
Security security.py JWT validation, HTTPBearer, IP whitelist
Database database.py Cliente Supabase (singleton psycopg2)
Router Público routers/public.py Endpoints sin autenticación
Router Interno routers/internal.py Endpoints protegidos (JWT + IP)
Diagrama de Flujo de Request
Request HTTP
    │
    ▼
┌─────────────────────┐
│ CORS Middleware     │  ← Valida origen (permiso cross-origin)
└──────────┬──────────┘
           │
           ▼
    ┌────────────────────────┐
    │ ¿Ruta protegida?       │
    └────────┬───────────────┘
             │
      ┌──────┴──────┐
      │NO           │YES
      ▼             ▼
┌──────────┐  ┌──────────────────────┐
│ Public   │  │ JWT + IP Validation  │
│ endpoint │  │ (security.py)        │
└────┬─────┘  └──────────┬───────────┘
     │                   │
     │       ┌───────────┴─────────┐
     │       │                     │
     │       ▼                     ▼
     │    Valid JWT?      IP in whitelist?
     │    & not expired?  & ALLOWED_IPS
     │       │                     │
     │       ├─ NO ──────► 401 Unauthorized
     │       │                     │
     │       └─ YES ───────────────┘
     │                   │
     └───────┬───────────┘
             │
             ▼
    ┌──────────────────┐
    │ Handler function │
    │ (routers/)       │
    └────────┬─────────┘
             │
             ▼
    ┌──────────────────┐
    │ Supabase query   │

ESTRUCTURA DE ARCHIVOS
SCHEMAS PYDANTIC
BlueprintCard  — Respuesta de Endpoints Públicos
Modelo de tarjeta de idea de negocio para consumo frontend.
StatusUpdate  — Request para Actualizar Estado
Modelo para solicitar cambio de estado de una idea.
Valores permitidos:
    │ (database.py)    │
    └────────┬─────────┘
             │
             ▼
        Response JSON
src/api/
├── server.py                # App FastAPI, middleware CORS, inicialización
├── database.py              # Cliente Supabase singleton
├── security.py              # JWT RS256 validation, HTTPBearer, IP whitelist
├── schemas.py               # Modelos Pydantic (BlueprintCard, StatusUpdate)
└── routers/
    ├── public.py            # Endpoints públicos (sin autenticación)
    │   ├── GET /api/blueprints/random
    │   └── GET /api/blueprints/{uuid}/documento_identidad
    │
    └── internal.py          # Endpoints protegidos (JWT + IP whitelist)
        ├── GET /api/blueprints/{uuid}/contrato
        └── PATCH /api/blueprints/{uuid}/status
class BlueprintCard(BaseModel):
    id: str                      # UUID de la idea
    nombre_empresa: str          # Nombre de la empresa/idea
    categoria: str               # Industria (de metadata.industria)
    score: int                   # Score 0-100 (score_empresa_agentica)
    cliente_ideal: str           # Lista de clientes (join de metadata.cliente_objetivo)
    problema: str                # Problema detectado (de metadata.problema)
    oferta_inicial: str          # Descripción/pitch (de metadata.idea_negocio)
    agentes_necesarios: list[str]# Nombres de subagentes (de params_json.subagentes[].nombre)
class StatusUpdate(BaseModel):
    status: Literal["borrador", "revisada", "publicada", "adquirida", "reservada"]
borrador  — Estado inicial (en revisión interna)
revisada  — Aprobada por equipo de Avril-RAG
publicada  — Disponible en el marketplace
reservada  — En proceso de negociación con Launch
adquirida  — Comprada / finalizado el contrato

ENDPOINTS PÚBLICOS
1. GET /api/blueprints/random
Descripción: Retorna 3 ideas de negocio aleatorias extraídas de la tabla ideas_negocio , formateadas como tarjetas.
Parámetros de Query: Ninguno
Respuesta: 200 OK
Errores posibles:
Flujo interno:
{
  "status": "success",
  "data": [
    {
      "id": "uuid-1",
      "nombre_empresa": "Acme Agentic",
      "categoria": "SaaS",
      "score": 85,
      "cliente_ideal": "Startups, PYMES",
      "problema": "Automatización de flujos manuales",
      "oferta_inicial": "Plataforma de agentes autónomos...",
      "agentes_necesarios": ["Agente Investigador", "Agente Redactor"]
    },
    {
      "id": "uuid-2",
      "nombre_empresa": "Beta AI",
      "categoria": "Enterprise",
      "score": 72,
      "cliente_ideal": "Grandes corporaciones",
      "problema": "Eficiencia operacional en procesos complejos",
      "oferta_inicial": "Suite de agentes especializados...",
      "agentes_necesarios": ["Agente Orquestador"]
    },
    {
      "id": "uuid-3",
      "nombre_empresa": "Gamma Solutions",
      "categoria": "FinTech",
      "score": 91,
      "cliente_ideal": "Bancos, fintechs",
      "problema": "Riesgo crediticio automatizado",
      "oferta_inicial": "Agentes de análisis financiero...",
      "agentes_necesarios": ["Agente Analista", "Agente Validador"]
    }
  ]
}
500 Internal Server Error  — Si no hay conexión a Supabase o error en la consulta
{
  "status": "error",
  "message": "Error al obtener blueprints"
}
1. Consulta los últimos 50 registros de ideas_negocio  (ordenados por created_at DESC )

2. GET /api/blueprints/{uuid}/documento_identidad
Descripción: Retorna el documento Markdown narrativo de identidad de una idea específica.
Parámetros de Path:
Respuesta: 200 OK
Errores posibles:
Flujo interno:
ENDPOINTS INTERNOS (PROTEGIDOS)
⚠  AUTENTICACIÓN REQUERIDA: Todos estos endpoints requieren:
3. GET /api/blueprints/{uuid}/contrato
Descripción: Retorna el contrato completo ContratoEmpresaAgentica  de una idea y realiza una reserva atómica (cambio
de estado publicada  → reservada ).
2. Selecciona 3 registros aleatorios (sin repetición)
3. Para cada idea:
Extrae campos de params_json  (metadata, subagentes)
Mapea a BlueprintCard
4. Retorna array de 3 BlueprintCard
uuid  (str): UUID de la idea
{
  "status": "success",
  "data": {
    "uuid": "uuid-1234",
    "nombre_empresa": "Acme Agentic",
    "documento": "# Identidad: Acme Agentic\n\n## Squads\n\n### Squad Investigación\n- Agente Web 
Crawler...\n\n## Runtime Topology\n...\n"
  }
}
404 Not Found  — Si la UUID no existe
{
  "status": "error",
  "message": "Idea no encontrada"
}
500 Internal Server Error  — Error de BD
1. Consulta ideas_negocio  por id = {uuid}
2. Extrae campo documento_identidad  de la fila
3. Si no existe → 404
4. Retorna documento Markdown
JWT válido firmado con RS256 (en header Authorization: Bearer <token> )
IP origen debe estar en ALLOWED_IPS  (.env)

Nota: Esta operación cambia el estado a reservada  SOLO si está en publicada . Si ya fue reservada, retorna 409
Conflict . Es idempotente en el sentido de que no cambia si ya está reservada.
Autenticación: JWT RS256 + IP whitelist
Parámetros de Path:
Respuesta: 200 OK
uuid  (str): UUID de la idea
{
  "status": "success",
  "data": {
    "id": "uuid-1234",
    "version": "1.1.0",
    "metadata": {
      "nombre": "Acme Agentic",
      "descripcion": "Plataforma de agentes autónomos para pymes",
      "origen": "https://techcrunch.com/...",
      "modelo_negocio": "SaaS",
      "industria": "Enterprise AI",
      "fecha_creacion": "2026-01-15T09:30:00Z",
      "tags": ["agentic", "ai", "saas"],
      "problema": "Automatización de procesos manuales",
      "solucion": "Suite modular de agentes especializados",
      "idea_negocio": "Plataforma plug-and-play...",
      "cliente_objetivo": ["Startups", "PYMES"],
      "propuesta_valor": "Reducción 80% de time-to-market",
      "ventaja_competitiva": "Arquitectura modular + training LLM propio",
      "competidores": ["Zapier", "Make", "CrewAI"],
      "score_empresa_agentica": 85,
      "score_viabilidad": 78,
      "score_automatizacion": 92
    },
    "contexto_empresa": {
      "dominio": "Process Automation",
      "modelo_operacion": "Fully Agentic",
      "conceptos_clave": ["Multi-agent", "RAG", "Tool Use"],
      "procesos_negocio": ["Consultoría", "Implementación", "Training"],
      "integraciones": ["Slack", "Salesforce", "SAP"],
      "herramientas_openclaw": ["OpenAI GPT-4", "Anthropic Claude"],
      "memoria_requerida": "16GB RAM, 8vCPU"
    },
    "subagentes": [
      {
        "id": "agente_investigador",
        "nombre": "Agente Investigador",
        "rol": "Búsqueda y síntesis de información",
        "modelo_llm": "auto",
        "prompt_sistema": "Eres un especialista en investigación...",
        "objetivo": "Encontrar información relevante sobre el cliente",
        "kpi_principal": "Precisión de búsqueda > 90%",
        "herramientas": ["google_search", "wikipedia_search", "arxiv_search"],
        "agentes_colaboradores": ["agente_redactor"],
        "skills": [
          {
            "nombre": "web_search",
            "descripcion": "Buscar en internet",

Errores posibles:
            "parametros": {"max_results": 10}
          }
        ]
      },
      {
        "id": "agente_redactor",
        "nombre": "Agente Redactor",
        "rol": "Redacción y edición de documentos",
        "modelo_llm": "auto",
        "objetivo": "Producir documentos de alta calidad",
        "kpi_principal": "Gramática perfecta + coherencia semántica",
        "herramientas": ["grammar_checker", "plagiarism_detector"],
        "agentes_colaboradores": ["agente_investigador"],
        "skills": [
          {
            "nombre": "writing",
            "descripcion": "Redactar textos profesionales"
          }
        ]
      }
    ],
    "orquestador": {
      "tipo_flujo": "secuencial",
      "agente_entrada": "agente_investigador",
      "agente_salida": "agente_redactor",
      "flujo_pasos": ["agente_investigador", "agente_redactor"],
      "prompt_orquestador": "Ejecuta los agentes en orden secuencial..."
    },
    "limites": {
      "tope_tokens_total": 5000,
      "tope_tokens_por_agente": 2000,
      "timeout_segundos": 300,
      "max_iteraciones": 5,
      "tope_gasto_usd": 5.0
    },
    "_pipeline": {
      "status_anterior": "borrador",
      "status_actual": "revisada",
      "timestamp_reserva": "2026-08-27T14:30:00Z"
    }
  }
}
401 Unauthorized  — JWT inválido o expirado
{
  "status": "error",
  "message": "Token inválido o expirado"
}
403 Forbidden  — IP origen no en whitelist
{
  "status": "error",
  "message": "IP no autorizada"
}
409 Conflict  — Idea no disponible (no está publicada , no existe, o ya fue reservada)

Flujo interno:
4. PATCH /api/blueprints/{uuid}/status
Descripción: Actualiza el estado de una idea de negocio.
Autenticación: JWT RS256 + IP whitelist
Parámetros de Path:
Parámetros de Body: StatusUpdate
Valores permitidos: borrador , revisada , publicada , adquirida , reservada
Respuesta: 200 OK
Errores posibles:
{
  "status": "error",
  "code": "IDEA_NO_DISPONIBLE",
  "action": "elegir_nueva_idea",
  "detail": "La idea no existe, no está publicada o ya fue reservada."
}
1. Valida JWT (firma RS256, expiración, claim sub )
2. Valida IP origen contra ALLOWED_IPS
3. Valida formato UUID
4. Intenta cambiar estado: publicada  → reservada  (operación atómica)
5. Si éxito → extrae params_json  (contrato completo v1.1.0)
6. Inyecta metadata de reserva en _pipeline  (status_actual, documento_identidad)
7. Si no está en publicada  → retorna 409 Conflict  con código IDEA_NO_DISPONIBLE
uuid  (str): UUID de la idea
{
  "status": "adquirida"
}
{
  "status": "success",
  "data": {
    "id": "uuid-1234",
    "nombre_empresa": "Acme Agentic",
    "status_anterior": "revisada",
    "status_nuevo": "publicada",
    "timestamp_actualizacion": "2026-08-27T14:45:00Z"
  }
}
400 Bad Request  — Status inválido (no está en Literal de 5 valores)
{
  "status": "error",
  "message": "Status inválido. Valores permitidos: borrador, revisada, publicada, adquirida, 

Flujo interno:
AUTENTICACIÓN JWT RS256
Visión General
La API utiliza JWT con firma asimétrica RS256 para proteger endpoints internos:
Flujo de Autenticación
reservada"
}
401 Unauthorized  — JWT inválido o expirado
403 Forbidden  — IP origen no en whitelist
404 Not Found  — UUID no existe
1. Valida JWT
2. Valida IP origen
3. Valida que status  esté en ["borrador", "revisada", "publicada"]
4. Consulta estado actual
5. Ejecuta UPDATE ideas_negocio SET status = {nuevo}, updated_at = NOW() WHERE id = {uuid}
6. Retorna estado anterior y nuevo con timestamp
Avril-RAG (servidor): Conserva la llave pública (public_key.pem ) para verificar firmas
Cliente (Launch): Recibe la llave privada (private_key.pem ) para firmar tokens
┌─────────────────────────────────────────────────────────────┐
│ Launch (cliente)                                            │
│                                                             │
│ 1. Lee llave privada                                        │
│    from $PRIVATE_KEY_PATH                                   │
│                                                             │
│ 2. Construye payload:                                       │
│    {                                                        │
│      "sub": "client-launch",   ← claim requerido           │
│      "iat": 1693234567,        ← timestamp emisión         │
│      "exp": 1693238167,        ← expiration (1 hora)       │
│      "custom": {...}           ← opcional                   │
│    }                                                        │
│                                                             │
│ 3. Firma con RS256 usando private_key                       │
│    token = JWT(payload, private_key, RS256)                 │
│                                                             │
│ 4. Envía HTTP request:                                      │
│    Authorization: Bearer <token>                            │
│                                                             │
└───────────────────┬──────────────────────────────────────────┘
                    │
                    ▼ HTTPS
         
┌─────────────────────────────────────────────────────────────┐
│ Avril-RAG (servidor)                                        │
│                                                             │
│ 5. Recibe token en header Authorization                     │
│                                                             │
│ 6. Lee llave pública                                        │

Construcción de Token (Ejemplo Python)
Validación en Servidor (Código Avril-RAG)
│    from JWT_PUBLIC_KEY_PATH                                 │
│                                                             │
│ 7. Verifica firma:                                          │
│    verify(token, public_key, RS256)                         │
│    ├─ Firma válida? → continuar                             │
│    └─ Firma inválida? → 401 Unauthorized                   │
│                                                             │
│ 8. Verifica expiración:                                     │
│    now() <= exp? → continuar                                │
│    now() > exp? → 401 Unauthorized                          │
│                                                             │
│ 9. Valida claim "sub":                                      │
│    sub == JWT_EXPECTED_SUB? → continuar                     │
│    sub != JWT_EXPECTED_SUB? → 401 Unauthorized              │
│                                                             │
│ 10. Procesa request ✓                                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
import jwt
from datetime import datetime, timedelta
# Leer llave privada (LAUNCH debe tener esto)
with open("private_key.pem", "rb") as f:
    private_key = f.read()
# Payload
payload = {
    "sub": "client-launch",
    "iat": datetime.utcnow(),
    "exp": datetime.utcnow() + timedelta(hours=1),
    "custom_claim": "valor_opcional"
}
# Firmar
token = jwt.encode(payload, private_key, algorithm="RS256")
# Usar en request
headers = {"Authorization": f"Bearer {token}"}
response = requests.get("https://api.avril-rag.com/api/blueprints/uuid/contrato", headers=headers)
# src/api/security.py
import jwt
from fastapi.security import HTTPBearer, HTTPAuthCredentials
def verify_jwt(credentials: HTTPAuthCredentials) -> dict:
    token = credentials.credentials
    
    # Leer llave pública
    with open(JWT_PUBLIC_KEY_PATH, "rb") as f:
        public_key = f.read()
    
    try:

Variables de Entorno Requeridas
Variable Valor Propósito
JWT_PUBLIC_KEY_PATH /path/to/public_key.pem Ubicación llave pública (servidor)
JWT_EXPECTED_SUB client-launch Claim "sub" esperado en token
MIDDLEWARE DE IPS
Visión General
Los endpoints internos (/contrato , /status ) incluyen un middleware de validación de IP origen. Solo las IPs en la whitelist
ALLOWED_IPS  pueden acceder.
Configuración
Variable de entorno: ALLOWED_IPS
Formato: Lista separada por comas
Flujo de Validación
Casos de Uso
        # Verificar firma
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"]
        )
        
        # Validar sub
        if payload.get("sub") != JWT_EXPECTED_SUB:
            raise HTTPException(status_code=401)
        
        return payload
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidSignatureError:
        raise HTTPException(status_code=401, detail="Firma inválida")
ALLOWED_IPS=203.0.113.45,198.51.100.23,192.0.2.1
# src/api/security.py
from fastapi import Request, HTTPException
def validate_ip_origin(request: Request):
    client_ip = request.client.host
    
    if client_ip not in ALLOWED_IPS.split(","):
        raise HTTPException(status_code=403, detail="IP no autorizada")

Caso ALLOWED_IPS Propósito
Desarrollo local 127.0.0.1,localhost Testing en máquina local
Integración Launch (prod) 203.0.113.45 IP estática del servidor Launch
Múltiples clientes (prod) 203.0.113.45,198.51.100.23,... Múltiples endpoints autorizados
Cualquier IP (inseguro) 0.0.0.0 ⚠  No usar en producción — permite acceso a todos
CORS
Configuración Actual
Recomendación para Producción
CONFIGURACIÓN
Variables de Entorno Requeridas
Variable Valor Propósito Ejemplo
SUPABASE_URL URL de Supabase REST 
API
Endpoint de la BD https://abc.supabase.co
SUPABASE_KEY API key anon/public de 
Supabase
Autenticación a Supabase eyJhbGc...
JWT_PUBLIC_KEY_PATH Ruta a llave pública RS256 Verificación de tokens /opt/avril-
rag/public_key.pem
JWT_EXPECTED_SUB Claim "sub" esperado en 
token
Validación de identidad del 
cliente
client-launch
ALLOWED_IPS Lista de IPs autorizadas 
(CSV)
Whitelist para endpoints 
internos
203.0.113.45,198.51.100.23
# src/api/server.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠  Permitir todos los orígenes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Producción: Especificar dominio frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://dashboard.mi-empresa.com",
        "https://launch.mi-empresa.com"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

Ejemplo .env
EJECUCIÓN
Desarrollo (con recarga automática)
Salida:
Acceso:
Producción
Con systemd (servidor VPS)
# Base de datos
SUPABASE_URL=https://abcdef123.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
# Autenticación JWT
JWT_PUBLIC_KEY_PATH=/opt/avril-rag/public_key.pem
JWT_EXPECTED_SUB=client-launch
# IP Whitelist
ALLOWED_IPS=203.0.113.45,198.51.100.23
cd /home/benito/Documentos/Proyecto RAG/rag_avril
# Activar entorno
source .venv/bin/activate
# Ejecutar con recarga automática
uvicorn src.api.server:app --reload --port 8000
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
Documentación interactiva (Swagger): http://localhost:8000/docs
Documentación alternativa (ReDoc): http://localhost:8000/redoc
Health check: http://localhost:8000/health
# Ejecutar en puerto 8000, vinculado a 0.0.0.0 (accesible externamente)
uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --workers 4
# 1. Copiar archivo de servicio
sudo cp /opt/avril-rag/deploy/avril-api.service /etc/systemd/system/
# 2. Recargar daemon
sudo systemctl daemon-reload
# 3. Activar y iniciar
sudo systemctl enable avril-api.service
sudo systemctl start avril-api.service
# 4. Verificar estado

INTEGRACIÓN CON LAUNCH
Flujo Completo
Cliente Python de Ejemplo
sudo systemctl status avril-api.service
# 5. Logs
sudo journalctl -u avril-api.service -f
┌──────────────────────┐
│ Launch (Cliente)     │
│                      │
│ 1. Leer private_key  │
│ 2. Construir JWT     │
│ 3. GET /random       │
│    → 3 blueprints    │
│                      │
│ 4. Mostrar tarjetas  │
│    al usuario        │
│                      │
│ 5. Usuario elige uno │
│                      │
│ 6. GET /contrato     │
│    (JWT + IP)        │
│    → Reserva + datos │
│                      │
│ 7. PATCH /status     │
│    (JWT + IP)        │
│    → cambiar a       │
│       "publicada"    │
│                      │
└──────────────┬───────┘
               │
               ▼ HTTPS
         
┌──────────────────────────────────┐
│ Avril-RAG (API)                  │
│                                  │
│ • Valida JWT (RS256)             │
│ • Verifica IP whitelist          │
│ • Retorna datos (params_json)    │
│ • Realiza reserva atómica        │
│ • Actualiza estado               │
│                                  │
└──────────────────────────────────┘
import jwt
import requests
from datetime import datetime, timedelta
# Configuración
PRIVATE_KEY_PATH = "private_key.pem"
API_BASE_URL = "https://api.avril-rag.com"

Notas Importantes
Referencias Relacionadas
JWT_EXPECTED_SUB = "client-launch"
ALLOWED_IP = "203.0.113.45"
# 1. Leer llave privada
with open(PRIVATE_KEY_PATH, "rb") as f:
    private_key = f.read()
# 2. Construir token
token = jwt.encode(
    {
        "sub": JWT_EXPECTED_SUB,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=1)
    },
    private_key,
    algorithm="RS256"
)
# 3. Headers
headers = {"Authorization": f"Bearer {token}"}
# 4. Obtener 3 blueprints aleatorios
response = requests.get(f"{API_BASE_URL}/api/blueprints/random")
blueprints = response.json()["data"]
print(f"Blueprints obtenidos: {len(blueprints)}")
# 5. Seleccionar uno
selected_uuid = blueprints[0]["id"]
print(f"Seleccionado: {blueprints[0]['nombre_empresa']}")
# 6. Obtener contrato completo (requiere JWT)
response = requests.get(
    f"{API_BASE_URL}/api/blueprints/{selected_uuid}/contrato",
    headers=headers
)
contrato = response.json()["data"]
print(f"Contrato obtenido, version: {contrato['version']}")
# 7. Cambiar estado a "publicada" (requiere JWT)
response = requests.patch(
    f"{API_BASE_URL}/api/blueprints/{selected_uuid}/status",
    json={"status": "publicada"},
    headers=headers
)
print(f"Estado actualizado: {response.json()['data']['status_nuevo']}")
1. Llave privada: Nunca debe estar versionada ni expuesta públicamente. Se entrega de forma segura a Launch.
2. Expiración de tokens: Configurada por defecto a 1 hora. Construir nuevo token para cada sesión.
3. IP whitelist: Configura la IP estática del servidor Launch en el archivo .env  del servidor Avril-RAG.
4. CORS: En producción, cambiar allow_origins=["*"]  por los dominios específicos de Launch.
Documentación del pipeline RAG: Documentacion.md

Integración con Launch (autenticación, construcción de tokens): INTEGRACION_LAUNCH.md
Schema del contrato: src/contracts/models.py
Módulo de seguridad: src/api/security.py