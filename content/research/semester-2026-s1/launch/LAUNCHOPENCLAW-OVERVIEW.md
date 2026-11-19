# LAUNCHOPENCLAW-OVERVIEW

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/LAUNCHOPENCLAW-DOCUMENTACION-COMPLETA.pdf`  
**Emitted:** 2026-08  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Overview LaunchOpenClaw v1.0; comparar con código actual.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

DOCUMENTACION
LaunchOpenClaw — Documentación Completa
Versión del documento: 1.0
Última actualización: Agosto 2026
Índice
1. Introducción
LaunchOpenClaw es una herramienta que orquesta la creación y despliegue de clústeres de
agentes de IA ("compañías") sobre infraestructura Docker local y en VPS workers remotos.
Cada compañía es un contenedor OpenClaw que ejecuta un CEO agent y múltiples sub-
agentes especializados, conectados entre sí y con capacidades de mensajería (Telegram) y
orquestación interna.
Stack tecnológico
Capa Tecnología
Runtime Node.js + TypeScript
API Framework Express 5.2
Validación Zod 4.4
1. Introducción
2. Arquitectura General
3. Prerrequisitos y Setup
4. Los Dos Flujos
5. Pipeline de Provisioning
6. Sistema de DNA
7. Referencia de Schemas
8. Referencia de API
9. Infraestructura VPS
10. Auto-Provisioning Contabo
11. Estado y Persistencia
12. Scripts y Operaciones
DOCUMENTACION
1 / 33

Capa Tecnología
Contenedores Docker + docker-compose
Comunicación remota SSH (ed25519 key + password fallback via sshpass)
Infraestructura cloud Contabo VPS (API REST, OAuth2)
LLM providers NVIDIA (nemotron-3-ultra-550b)
Integración externa Telegram Bot API, Avril RAG (JWT RS256)
Frontend Next.js 14 (App Router, Tailwind, Framer Motion)
2. Arquitectura General
Componentes
El sistema se divide en cinco bloques con estas responsabilidades:
Frontend (puerto 3001)
Master Server (puerto 3000)
Almacenamiento local (data/ )
Ejecución de contenedores
Next.js Launcher UI — wizard que recoge el contrato y lo envía como POST
/api/companies  al Master.
Express API — expone los 4 endpoints (Flujo A, Flujo B, estado de deploy, status de
Contabo).
provisionCompany()  — pipeline de provisioning en background.
DNA Injector — escribe los markdown en el workspace de cada agente.
composer.ts  — genera el docker-compose.yml .
capacity-service + vps-scheduler — calculan capacidad y eligen el servidor de
destino.
contabo-provisioner — adquisición automática de VPS cuando la flota queda sin slots.
deployments.json  — estado de los deploys.
deployments/<id>.log  — logs JSONL por deploy.
vps-servers.json  — inventario de VPS.
agents/<company>/  — DNA + config + compose.
auto-provisioning.json  — mutex de seguridad (evita doble compra).
Docker local: contenedor oc-<company> .
DOCUMENTACION
2 / 33

Servicios externos
Flujo de llamadas principal
Flujo de datos de alto nivel
El flujo es estrictamente secuencial:
Estructura de directorios del proyecto
VPS workers remotos: contenedor oc-<company>  vía SSH.
NVIDIA API — inferencia LLM.
Telegram Bot API — pairing y mensajería.
Contabo API — aprovisionamiento de VPS (createInstance() ).
Avril RAG API — contratos del Flujo B (getContrato() ).
1. El frontend envía POST /api/companies  al Master API.
2. El Master valida, delega en provisionCompany()  y calcula capacidad (capacity-service
→ vps-scheduler).
3. Según el destino elegido se despliega en Docker local (docker-compose up ) o en un
VPS remoto (tar-over-SSH), persistiendo el estado en deployments.json  y los logs en
deployments/<id>.log .
4. Si no hay slots libres, el contabo-provisioner crea una instancia nueva vía
createInstance()  en la API de Contabo.
5. El contenedor oc-<company>  resultante consume NVIDIA y Telegram Bot API.
1. El cliente envía el contrato.
2. Validación Zod del contrato.
3. Mapeo al formato interno InternalRequest .
4. Cálculo de capacidad + schedule (VPS scheduler).
5. Respuesta inmediata HTTP 202 con deploymentId .
6. En background: provisionCompany() .
7. DNA injection (markdown → workspace).
8. Generación de openclaw.json  + docker-compose.yml .
9. docker-compose up -d .
10. Healthcheck (timeout 180 s).
11. status: ready  con URL funcional.
LaunchOpenClaw/
├── src/                          # Backend TypeScript (14 archivos, 
~3,500 líneas)
│   ├── server.ts                 # Entry point, rutas, pipeline principal
DOCUMENTACION
3 / 33

3. Prerrequisitos y Setup
Dependencias del sistema
Requisito Mínimo Verificación
Node.js 18+ node --version
npm 8+ npm --version
Docker 20.10+ docker --version
│   ├── schemas.ts                # Zod schemas + mappers
│   ├── composer.ts               # Generador de docker-compose.yml
│   ├── deployment-store.ts       # Store persistente en memoria
│   ├── deployment-executor.ts    # Deploy remoto vía SSH
│   ├── capacity-service.ts       # Conteo de contenedores por VPS
│   ├── capacity-guard.ts         # Guardián compartido de capacidad
│   ├── vps-scheduler.ts          # Scheduler first-fit
│   ├── vps-provisioner.ts        # Preparación de VPS remotos
│   ├── contabo-client.ts         # Cliente API de Contabo
│   ├── contabo-provisioner.ts    # Auto-provisioning completo
│   ├── sudo-utils.ts             # SSH/SCP/tar exec con fallback
│   ├── rag-client.ts             # Cliente Avril RAG (Flujo B)
│   └── logger.ts                 # Logging JSONL por deploy
├── frontend/                     # Next.js 14 (puerto 3001)
│   └── src/app/page.tsx          # Launcher UI single-page
├── scripts/                      # Shell scripts operacionales
├── data/                         # Estado runtime (gitignored)
│   ├── deployments.json          # Registros de deploy
│   ├── deployments/              # Logs JSONL por deploy
│   ├── vps-servers.json          # Inventario VPS
│   ├── agents/                   # Workspaces de compañías
│   ├── auto-provisioning.json    # Marker de seguridad
│   ├── auto-provision.log        # Audit trail
│   └── contabo-secrets.json      # Cache de IDs de secrets
├── secrets/                      # Private key PEM (gitignored)
├── Dockerfile                    # Imagen base openclaw-base
├── docker-entrypoint.sh          # Entry point customizado
├── docker-compose.yml            # Template de referencia
├── package.json                  # Express 5, Zod 4, dotenv
├── tsconfig.json                 # ES2022, commonjs, strict
└── .env                          # Secrets de runtime (gitignored)
DOCUMENTACION
4 / 33

Requisito Mínimo Verificación
docker-compose 2.x (plugin o standalone) docker compose version
sudo passwordless sudo -n echo ok
SSH key ed25519 ls ~/.ssh/id_ed25519
sshpass (para password fallback) which sshpass
Checklist de instalación para pruebas como Master local
# Herramienta Verificar 
(si ya lo 
tienes)
Instalar si falta (Debian/Ubuntu)
1 Node.js ≥ 18 
+ npm ≥ 8
node --
version 
&& npm --
version
curl -fsSL 
https://deb.nodesource.com/setup_20.x \| 
sudo -E bash - && sudo apt-get install -y 
nodejs
2 Docker CE + 
compose + 
buildx
docker --
version 
&& 
docker 
compose 
version 
&& 
docker 
buildx 
version
Repo oficial Docker (igual que provision-vps.sh ):
sudo apt-get update -qq && sudo apt-get 
install -y -qq ca-certificates curl gnupg &&
sudo install -m 0755 -d /etc/apt/keyrings &&
curl -fsSL 
https://download.docker.com/linux/ubuntu/gpg
\| sudo gpg --dearmor -o 
/etc/apt/keyrings/docker.gpg && echo "deb 
[arch=$(dpkg --print-architecture) signed-
by=/etc/apt/keyrings/docker.gpg] 
https://download.docker.com/linux/ubuntu 
$(lsb_release -cs) stable" \| sudo tee 
/etc/apt/sources.list.d/docker.list > 
/dev/null && sudo apt-get update -qq && sudo
apt-get install -y -qq docker-ce docker-ce-
cli containerd.io docker-buildx-plugin 
docker-compose-plugin
3 sudo 
passwordless 
+ usuario en 
grupo docker
sudo -n 
true  y 
docker 
ps  sin 
sudo
sudo usermod -aG docker $USER  (reloguear 
sesión) y añadir entrada en /etc/sudoers
4 Imagen 
openclaw-
base:latest
docker 
images 
openclaw-
base
bash scripts/build-base-image.sh
5 UFW (firewall) sudo ufw 
status
sudo apt-get install -y ufw  — la API ejecuta 
sudo ufw allow/delete <puerto>/tcp  por deploy
DOCUMENTACION
5 / 33

# Herramienta Verificar 
(si ya lo 
tienes)
Instalar si falta (Debian/Ubuntu)
6 SSH client + 
sshpass (solo 
para VPS 
remotos)
command -
v ssh 
scp ssh-
copy-id 
sshpass
sudo apt-get install -y openssh-client 
sshpass  + key ~/.ssh/id_ed25519
7 Herramientas 
de prueba
command -
v curl 
jq 
python3
sudo apt-get install -y curl jq python3  (par
los curls de §8 y measure-launch.sh )
8 PM2 
(opcional)
command -
v pm2
npm i -g pm2
9 Dependencias 
del repo
— npm install  (raíz) y cd frontend && npm instal
10 .env  + 
secrets/
test -f 
.env
Flujo A: mínimo NVIDIA_API_KEY  · Flujo B: .env  +
secrets/private_key.pem
Verificación rápida de que todo está listo:
En este modo el Master despliega los contenedores oc-*  en Docker de tu propia máquina
(host ports desde 18890); ninguna instalación apunta a un VPS. Los requisitos 6 y 8 solo
hacen falta si vas a probar contra VPS remotos o con PM2.
Variables de entorno (.env )
node --version && npm --version && docker --version && docker compose 
version && \
docker buildx version && sudo -n true && docker images openclaw-base | 
grep -q latest && \
command -v curl jq python3
# LLM Providers
NVIDIA_API_KEY=nvapi-...
# Telegram (default admin)
TELEGRAM_BOT_TOKEN=tu-token
TELEGRAM_ADMIN_ID=tu-id-numerico
# Contabo API (desde my.contabo.com/api/details)
CONTABO_CLIENT_ID=INT-...
CONTABO_CLIENT_SECRET=...
DOCUMENTACION
6 / 33

Comandos principales (npm)
Iniciar con PM2
PM2 mantiene los procesos vivos, centraliza logs y permite auto-arranque al reiniciar el
host.
CONTABO_API_USER=
CONTABO_API_PASSWORD=
# Contabo VPS settings
CONTABO_VPS_PRODUCT_ID=V91
CONTABO_VPS_REGION=EU
CONTABO_VPS_PERIOD=1
CONTABO_SSH_KEY_PATH=~/.ssh/id_ed25519
CONTABO_VPS_ROOT_PASSWORD=Zas37Ah36N8dV
# Modo simulación (sin llamadas reales a Contabo)
DRY_RUN=false
# Avril RAG (Flujo B)
AVRIL_RAG_API_URL=http://13.140.138.74:8000
PRIVATE_KEY_PATH=./secrets/private_key.pem
AVRIL_RAG_SUB=launch_backend
# IP pública del Master Server
PUBLIC_IP=localhost
# Backend
npm install
npm run dev          # ts-node src/server.ts (hot reload)
npm run build        # tsc → dist/ (typecheck)
npm run start        # ts-node src/server.ts (igual que dev, sin reload)
npm run start:prod   # node dist/server.js (requiere npm run build previo)
# Frontend
cd frontend && npm install && npm run dev   # Puerto 3001
# Producción del frontend (requiere el build previo)
cd frontend && npm run build && npm run start
npm i -g pm2          # instalar el gestor (solo una vez)
DOCUMENTACION
7 / 33

Backend (API, puerto 3000):
Frontend (UI, puerto 3001):
Gestión del cluster:
Construcción de la imagen base
La imagen openclaw-base:latest  es un derivado de
ghcr.io/openclaw/openclaw:latest  con un entrypoint customizado. Debe existir tanto en
el host local como en cada VPS worker.
Este script:
4. Los Dos Flujos
# Desarrollo
pm2 start npm --name launchopenclaw-api -- run dev
# Producción
npm run build
pm2 start npm --name launchopenclaw-api -- run start:prod
# Desarrollo
pm2 start npm --name launchopenclaw-frontend --cwd frontend -- run dev
# Producción (requiere antes: cd frontend && npm run build)
pm2 start npm --name launchopenclaw-frontend --cwd frontend -- run start
pm2 status                  # estado de los procesos
pm2 logs                    # logs combinados (--lines 200)
pm2 restart launchopenclaw-api
pm2 save                    # persistir la lista de procesos
pm2 startup                 # imprimir el comando de auto-arranque al boot
bash scripts/build-base-image.sh
1. Hace pull de ghcr.io/openclaw/openclaw:latest
2. Detecta arquitectura (amd64/arm64)
3. Construye openclaw-base:latest  con el Dockerfile  y docker-entrypoint.sh  local
DOCUMENTACION
8 / 33

LaunchOpenClaw expone dos rutas de entrada que convergen en el mismo pipeline de
provisioning. Cada flujo tiene su propio schema Zod exclusivo — mezclar schemas entre
flujos produce un 400.
Flujo A (Wizard): el Frontend Wizard envía POST /api/companies  con el body
ContratoAvrilSchema  → el Master valida y mapea con mapContratoAvrilToInternal() .
Flujo B (RAG): el Cliente RAG (Banco de Ideas) envía POST /iniciar/:uuid  con body {
telegramToken? }  → el Master obtiene el contrato con getContrato(uuid)  y lo mapea
con mapContratoToInternal() .
Ambos flujos convergen en el mismo InternalRequest , que se entrega al pipeline
compartido provisionCompany() .
Flujo A: Wizard (POST /api/companies )
El frontend envía un ContratoAvrilSchema  completo con la idea de negocio, datos del
fundador, configuración de deploy y perfil de riesgo. El mapper
mapContratoAvrilToInternal  transforma esto al formato interno InternalRequest :
La secuencia completa es:
Genera departamentos según el perfil_riesgo : conservative (4 agentes: researcher,
compliance_guard, ops_coordinator, brand_guardian), balanced (4 agentes: researcher,
ops_coordinator, publisher, brand_guardian), ambitious (4 agentes: scout,
growth_operator, publisher, brand_guardian)
Deriva scores del perfil de riesgo (empresa_agentica, viabilidad, automatización)
Calcula límites (timeout, iteraciones, gasto USD) a partir de horas_semana  y
perfil_riesgo
Genera companyId  sanitizando idea.nombre  (lowercase, underscores, sin caracteres
especiales)
1. Frontend → Master: POST /api/companies  con ContratoAvrilSchema .
2. Master: valida con Zod y mapea con mapContratoAvrilToInternal() .
3. Master → VPS Scheduler: computeCapacities()  + schedule() .
4. VPS Scheduler → Master: { server, available } .
5. Master: deployments.create(deploymentId) .
6. Master → Frontend: 202 { deploymentId, status: 'pending' } .
7. Master → provisionCompany(): arranca el pipeline en background (fire-and-forget).
8. provisionCompany(): DNA injection → config → compose → docker-up.
9. provisionCompany(): healthcheck 180 s.
10. provisionCompany() → Master: status: 'ready'  + URL.
11. Frontend → Master (poll cada 3 s): GET /api/companies/:id .
12. Master → Frontend: { status: 'ready', url: 'http://...' } .
DOCUMENTACION
9 / 33

Flujo B: RAG (POST /iniciar/:uuid )
El cliente RAG envía un UUID. El Master fetcha el contrato completo desde la API de Avril
RAG, lo valida contra ContratoEmpresaSchema , y lo mapea con mapContratoToInternal :
La secuencia completa es:
Si el RAG responde 409  (idea ya adquirida):
Si el RAG responde 200  con contrato válido:
Errores exclusivos por flujo
Código Flujo Significado
400 A Body no cumple ContratoAvrilSchema
400 B UUID con formato inválido
409 B Idea ya adquirida en el RAG (IDEA_NO_DISPONIBLE )
502 B Contrato del RAG no cumple ContratoEmpresaSchema
503 Ambos Sin capacidad en ningún servidor
5. Pipeline de Provisioning
La función provisionCompany()  en src/server.ts  ejecuta 7 fases en secuencia. Se
ejecuta en background después de que el endpoint retorna 202. Cada fase tiene timing
El primer subagente del array se convierte en el CEO (mainAgent )
El resto se convierten en departamentos
Se marca la idea como adquirida  en el RAG (PATCH no bloqueante)
1. Cliente RAG → Master: POST /iniciar/:uuid  con { telegramToken? } .
2. Master: valida el formato del UUID.
3. Master → Avril RAG API: GET /api/blueprints/:uuid/contrato  (JWT RS256).
Master → Cliente RAG: 409 { code, action: 'elegir_nueva_idea' } .
1. Master: mapContratoToInternal() .
2. Master → VPS Scheduler: computeCapacities()  + schedule() .
3. Master: deployments.create(deploymentId) .
4. Master → Cliente RAG: 202 { deploymentId, status: 'pending' } .
5. Master → Avril RAG API: PATCH de la idea como adquirida  (no bloqueante).
6. Master → provisionCompany(): pipeline en background.
DOCUMENTACION
10 / 33

propio almacenado en metrics.phases .
Resumen del pipeline en texto
Paso Acción Detalle
1 DNA 
Injection
markdown → workspace/
2 Config openclaw.json  + abrir puerto en ufw
3 Compose generar docker-compose.yml
4 Docker up Local: docker-compose up -d  · Remoto: tar-over-SSH + 
docker compose up -d
5 Healthcheck polling de salud (máx. 180 s)
6 Telegram si hay telegramToken , espera el pairing
7 Final ready  (url + metrics) o failed  (cleanupDeployment() )
Decisión de destino (paso 4): si el servidor seleccionado es el local se despliega con
docker-compose directamente; si es un VPS remoto se hace tar-over-SSH antes del up .
Resultado (pasos 5–7): si el healthcheck no pasa al cabo de 180 s se va directo a failed
con cleanup. Si pasa y hay telegramToken , se ejecuta el Telegram Pairing Watcher antes
de marcar ready .
Estados de un deployment
Estado actual Evento Estado siguiente
(inicial) deployments.create() pending
pending provisionCompany()  inicia provisioning
provisioning healthcheck OK ready
provisioning error en cualquier fase failed
ready reconciliación detecta contenedor muerto stale
failed prune después de 7 días (eliminado)
stale — (eliminado)
Fase 1: DNA Injection
Crea directorios en data/agents/<companyId>/  y escribe archivos Markdown que definen
la identidad, personalidad, equipo, herramientas y contexto del usuario para cada agente.
DOCUMENTACION
11 / 33

CEO (workspace/): 5 archivos — IDENTITY.md, SOUL.md, AGENTS.md, USER.md,
TOOLS.md
Sub-agentes (workspace-/): 2 archivos — AGENTS.md, TOOLS.md
Ver Sección 6: Sistema de DNA para detalles completos.
Fase 2: Config + Firewall
Fase 3: Generación de Compose
generateCompanyCompose()  en src/composer.ts  produce un YAML con:
Parámetro Valor
Imagen openclaw-base:latest
Container 
name
oc-<companyId>
User 0:0  (root)
SHM 512MB
Memoria 1GB
CPUs 2.25
PIDs 300
Puerto <host_port>:18789
Command ['gateway']
Healthcheck node -e fetch('http://127.0.0.1:18789/healthz')  cada 30s
Restart always
Heap Node --max-old-space-size=768
Volumes openclaw.json  (ro), ./workspace , ./workspace-<role>  por cada 
departamento
Fase 4: Docker Up
Local:
1. Puerto dinámico: Local usa net.createServer  para encontrar puerto libre desde
18890. Remoto escanea docker ps  para puertos en uso + un reservedPorts  in-
memory.
2. openclaw.json : Se genera con gateway config, Telegram channel, lista de agentes con
workspaces, permisos de sub-agentes, herramientas, y límites del contrato.
3. UFW: sudo ufw allow <port>/tcp  (solo local).
4. Ownership: sudo chown -R 1000:1000 "<companyBaseDir>" .
DOCUMENTACION
12 / 33

Remoto (via SSH):
Fase 5: Healthcheck
Polling de docker inspect --format='{{.State.Health.Status}}'  cada 2-3 segundos
con timeout de 180 segundos. Para servidores remotos se ejecuta vía SSH.
Fase 6: Telegram Pairing Watcher
Si se proporcionó telegramToken , se spawna docker logs -f oc-<companyId>  y se
parsean líneas en busca de:
Cuando ambos se capturan, se ejecuta docker exec oc-<companyId> openclaw pairing
approve telegram <code>  y se persiste el user ID en openclaw.json →
channels.telegram.allowFrom .
Fase 7: Completado / Error
Éxito: deployments.update()  con status: 'ready' , url: 'http://<host>:
<port>/#token=<gatewayToken>' , y metrics  con tiempos por fase.
Error: cleanupDeployment()  ejecuta en orden:
Todas las operaciones de cleanup son best-effort (catch silencioso, nunca lanzan).
6. Sistema de DNA
docker-compose -f <path>/docker-compose.yml -p oc-<companyId> up -d
1. VPSProvisioner.checkAndPrepare()  — verifica Docker, buildx, compose, imagen
base
2. tarCopy()  — streaming tar sobre SSH al directorio /tmp/oc-<companyId>/
3. sed  remoto — reescribe paths de volúmenes de absolutos a relativos
4. docker compose -p oc-<companyId> up -d  con env vars (PUBLIC_IP ,
OPENCLAW_GATEWAY_TOKEN )
Your Telegram user id: <dígitos>  — captura el user ID
Pairing code: <4-12 alfanuméricos>  — captura el código
1. docker-compose down --remove-orphans  (local) o cleanupRemote()  (remoto)
2. sudo ufw delete allow <port>/tcp  (solo local)
3. fs.rm(companyBaseDir, { recursive: true })
4. deployments.update()  con status: 'failed'  y el mensaje de error
DOCUMENTACION
13 / 33

La "DNA" es un conjunto de archivos Markdown generados a partir del contrato de la
empresa y escritos en el workspace de cada agente. Estos archivos definen la identidad,
personalidad, equipo, herramientas y contexto que OpenClaw carga al iniciar el contenedor.
Estructura en disco
Archivos del CEO (5 archivos)
IDENTITY.md
Metadatos de identidad del agente: nombre, rol, emoji, descripción, versión del contrato,
objetivo, KPI principal, industria, modelo de negocio, scores (empresa_agentica, viabilidad,
automatización), origen, tags, cliente objetivo, competidores, dominio, modelo de operación,
conceptos clave, memoria requerida, integraciones, y topes de tokens/gasto.
SOUL.md
Personalidad y tono del CEO: misión global (plan de negocio), problema que resuelve,
solución que ofrece, propuesta de valor, idea de negocio, cliente objetivo, ventaja
competitiva, competidores, procesos de negocio, prompt de orquestación, y las
instrucciones de personalidad del campo soul .
AGENTS.md
Directorio de equipo y SOPs: lista de todos los departamentos con IDs, nombres y roles;
skills del CEO; agentes colaboradores; instrucciones de comunicación (delegación
data/agents/<companyId>/
├── openclaw.json                  # config del gateway
├── docker-compose.yml             # definición del contenedor
├── workspace/                     # CEO (5 archivos de DNA)
│   ├── IDENTITY.md
│   ├── SOUL.md
│   ├── AGENTS.md
│   ├── USER.md
│   └── TOOLS.md
├── workspace-researcher/          # sub-agente (2 archivos)
│   ├── AGENTS.md
│   └── TOOLS.md
├── workspace-ops_coordinator/     # sub-agente (2 archivos)
│   ├── AGENTS.md
│   └── TOOLS.md
└── workspace-publisher/           # sub-agente (2 archivos)
    ├── AGENTS.md
    └── TOOLS.md
DOCUMENTACION
14 / 33

jerárquica vía /subagents spawn , mensajería directa, visibilidad total del cluster); flujo de
operación (pasos del orquestador); tipo de flujo; agente de entrada/salida; y capacidades de
orquestación (sessions_spawn , agent_message ).
USER.md
Contexto del usuario: "Este agente pertenece a la infraestructura privada de InstantStartup.
El usuario interactúa principalmente a través de la interfaz de Telegram o el Dashboard."
TOOLS.md
Herramientas del ecosistema: lista de herramientas OpenClaw del contrato (orchestration,
subagents_spawn, agent_message, etc.) e integraciones (Telegram, etc.).
Archivos de Sub-agentes (2 archivos)
AGENTS.md
Instrucciones operativas específicas: empresa, misión de la empresa, nombre y rol del
agente, misión específica (objetivo), KPIs principales, agentes colaboradores, skills,
instrucciones del sistema (soul), y reglas de comportamiento.
TOOLS.md
Convenciones de herramientas: lista de herramientas específicas del sub-agente, con nota
de solicitar recursos adicionales al CEO si es necesario.
7. Referencia de Schemas
Esquema de schemas y relaciones
Schema Campos principales Notas
ContratoAvrilSchema contrato_tipo  
("avril_wizard_v1"), 
version , idea , fundador , 
deploy , _pipeline?
Exclusivo del Flujo A
ContratoEmpresaSchema version , metadata , 
contexto_empresa , 
subagentes[]  (min 1), 
orquestador , limites? , 
_pipeline?
Exclusivo del Flujo B
MetadataSchema nombre  (2-100), 
descripcion  (10-500), 
score_empresa_agentica , 
score_viabilidad , 
score_automatizacion
DOCUMENTACION
15 / 33

Schema Campos principales Notas
origen , problema , 
solucion , scores 0-100
SubagenteSchema id , nombre , rol , 
objetivo , kpi_principal , 
herramientas[] , 
skills[]  (min 1)
Cada subagente contiene 
SkillSchema[]
SkillSchema nombre , descripcion? , 
parametros?
—
OrquestadorSchema tipo_flujo  (enum), 
agente_entrada? , 
agente_salida? , 
flujo_pasos?
—
LimitesSchema tope_tokens_total?  (min 
1000), 
tope_tokens_por_agente?  
(min 500), 
timeout_segundos?  (min 
10), max_iteraciones?  
(min 1), tope_gasto_usd?  
(min 0)
—
ContextoEmpresaSchema dominio , 
modelo_operacion , 
conceptos_clave[] , 
procesos_negocio[] , 
integraciones[]
—
InternalRequest companyId , 
plandeempresa , 
mainAgent , 
departments[] , 
telegramToken? , 
metadata? , 
contexto_empresa? , 
orquestador? , limites?
Formato interno unificado 
de ambos flujos
Relaciones de composición: ContratoEmpresaSchema  agrega MetadataSchema ,
ContextoEmpresaSchema , SubagenteSchema[] , OrquestadorSchema  y LimitesSchema? ;
cada SubagenteSchema  incluye SkillSchema[] .
Mappers:
ContratoAvrilSchema (Flujo A)
mapContratoAvrilToInternal(ContratoAvrilSchema) → InternalRequest
mapContratoToInternal(ContratoEmpresaSchema) → InternalRequest
DOCUMENTACION
16 / 33

Generado por el wizard del Dashboard. Discriminador: contrato_tipo:
"avril_wizard_v1" .
ContratoEmpresaSchema (Flujo B)
Fetchado desde el RAG API. Contiene el contrato completo con sub-agentes pre-definidos.
{
  contrato_tipo: "avril_wizard_v1",      // literal, requerido
  version: "1.0.0",                      // semver
  idea: {
    nombre: string (1-100),              // nombre de la empresa
    idea_original: string,               // descripción de la idea
    problema: string,
    cliente_objetivo: string,
    propuesta_valor: string,
    monetizacion: string[],              // ej: ["freemium", 
"suscripción"]
    modelo_negocio: string[],            // ej: ["B2B", "SaaS"]
    canales: string[],                   // ej: ["telegram", "web"]
    nivel_automatizacion: string,
    perfil_riesgo: "conservative" | "balanced" | "ambitious"
  },
  fundador: {
    nombre: string,
    mercados: string[],
    idiomas: string[],
    horas_semana: string,                // ej: "10-20 hrs", "40+"
    habilidades: string[]
  },
  deploy: {
    idioma_preferido: "en" | "es",
    modelo_ceo: string,                  // ej: "nvidia/nemotron-3-ultra-
550b-a55b"
    telegram_token?: string
  },
  _pipeline?: PipelineSchema
}
{
  version: "MAJOR.MINOR.PATCH",
  metadata: MetadataSchema,
  contexto_empresa: ContextoEmpresaSchema,
DOCUMENTACION
17 / 33

Mappers
mapContratoAvrilToInternal()  — Transforma el wizard en InternalRequest :
mapContratoToInternal()  — Transforma el contrato RAG en InternalRequest :
InternalRequest (formato interno unificado)
  subagentes: SubagenteSchema[] (min 1),
  orquestador: OrquestadorSchema,
  limites?: LimitesSchema,
  _pipeline?: PipelineSchema
}
Genera companyId  sanitizando idea.nombre
Genera departamentos según perfil_riesgo  (3 perfiles con 4 agentes cada uno)
Deriva scores (empresa_agentica: 78/84/90, viabilidad: 92/86/82, automatización:
60/80/92)
Calcula límites: max_iteraciones  y timeout_segundos  de horas_semana ,
tope_gasto_usd  de perfil_riesgo
Genera flujo de operación secuencial con CEO → departamentos → CEO
Primer subagente → mainAgent  (CEO)
Resto → departments[]
companyId  de metadata.nombre
plandeempresa  de metadata.descripcion
interface InternalRequest {
  companyId: string;                    // sanitizado de nombre
  plandeempresa: string;                // plan de negocio en texto
  version?: string;
  mainAgent: {                          // CEO
    role: string;                       // siempre "ceo"
    nombre?: string;
    model?: string;
    soul?: string;                      // prompt de personalidad
    skills?: { nombre, descripcion?, parametros? }[];
    objetivo?: string;
    herramientas?: string[];
    agentes_colaboradores?: string[];   // IDs de departamentos
  };
  departments: AgentShape[];            // sub-agentes especializados
  telegramToken?: string;
DOCUMENTACION
18 / 33

8. Referencia de API
El Master Server escucha en el puerto 3000 (configurable vía PORT ). No hay autenticación
HTTP — se asume red de confianza.
POST /api/companies  — Flujo A
Request:
Ejemplo con curl:
  metadata?: MetadataSchema;
  contexto_empresa?: ContextoEmpresaSchema;
  orquestador?: OrquestadorSchema;
  limites?: LimitesSchema;
  pipeline?: PipelineSchema;
}
Content-Type: application/json
Body: ContratoAvrilSchema (ver Sección 7)
curl -s -X POST http://localhost:3000/api/companies \
  -H 'Content-Type: application/json' \
  -d '{
    "contrato_tipo": "avril_wizard_v1",
    "version": "1.1.0",
    "idea": {
      "nombre": "mi_empresa",
      "idea_original": "Marketplace de servicios freelance con IA.",
      "problema": "Los freelancers pierden tiempo buscando clientes.",
      "cliente_objetivo": "Freelancers",
      "propuesta_valor": "Conexion automatizada entre oferta y demanda.",
      "monetizacion": ["SaaS"],
      "modelo_negocio": ["Suscripcion"],
      "canales": ["Web"],
      "nivel_automatizacion": "Alto",
      "perfil_riesgo": "balanced"
    },
    "fundador": {
      "nombre": "Juan Perez",
      "mercados": ["Latam"],
DOCUMENTACION
19 / 33

Respuesta 202 (éxito):
Respuesta 400 (validación):
Respuesta 503 (sin capacidad):
POST /iniciar/:uuid  — Flujo B
Request:
      "idiomas": ["es"],
      "horas_semana": "20-40 hrs",
      "habilidades": ["DevOps"]
    },
    "deploy": {
      "idioma_preferido": "es",
      "modelo_ceo": "nvidia/nemotron-3-ultra-550b-a55b"
    }
  }'
{
  "success": true,
  "deploymentId": "uuid-v4",
  "companyId": "mi_empresa",
  "status": "pending",
  "timestamps": { "created": 1724700000000 }
}
{
  "success": false,
  "error": "Validation failed",
  "errors": [
    { "field": "idea.nombre", "message": "Idea name is required" }
  ]
}
{
  "success": false,
  "error": "Todos los servidores alcanzaron su capacidad máxima. Intenta 
más tarde."
}
DOCUMENTACION
20 / 33

Ejemplo con curl:
Respuesta 202 (éxito): Igual que Flujo A.
Respuesta 400 (UUID inválido):
Respuesta 409 (idea adquirida):
Respuesta 502 (contrato inválido del RAG):
GET /api/companies/:id  — Estado del deploy
El :id  puede ser un deploymentId  o un companyId .
Ejemplo con curl:
Respuesta 200:
Content-Type: application/json
Body: { "telegramToken": "opcional" }
curl -s -X POST http://localhost:3000/iniciar/3f2a1b4c-0000-4000-8000-
000000000000 \
  -H 'Content-Type: application/json' \
  -d '{"telegramToken": "1234567890:AAH..."}'
{ "success": false, "error": "Invalid UUID format" }
{
  "success": false,
  "error": "Idea no disponible",
  "code": "IDEA_NO_DISPONIBLE",
  "action": "elegir_nueva_idea"
}
{
  "success": false,
  "error": "Invalid contract received from RAG",
  "errors": [...]
}
curl -s http://localhost:3000/api/companies/<deploymentId> | jq .
DOCUMENTACION
21 / 33

Respuesta 404:
GET /api/contabo/status  — Pre-flight de Contabo
Verifica la integración con Contabo usando solo endpoints GET gratuitos.
Ejemplo con curl:
{
  "success": true,                    // true solo cuando status === 
'ready'
  "deploymentId": "uuid-v4",
  "companyId": "mi_empresa",
  "status": "ready",
  "url": "http://1.2.3.4:18890/#token=mi_empresa_master_token",
  "error": null,
  "metrics": {
    "totalMs": 45000,
    "phases": {
      "dna": 1200,
      "config": 800,
      "compose-gen": 200,
      "docker-up": 3500,
      "healthcheck": 38000
    }
  },
  "timestamps": {
    "created": 1724700000000,
    "provisioning": 1724700000500,
    "ready": 1724700045000
  },
  "logs": [
    {
      "phase": "dna",
      "duration": 1200,
      "level": "INFO",
      "message": "DNA injection complete"
    }
  ]
}
{ "success": false, "error": "Deployment not found: <id>" }
DOCUMENTACION
22 / 33

Respuesta 200:
9. Infraestructura VPS
Flota de servidores
El inventario se persiste en data/vps-servers.json :
curl -s http://localhost:3000/api/contabo/status | jq .
{
  "success": true,
  "config": { "ok": true, "message": "Credentials configured" },
  "auth": { "ok": true, "message": "Auth OK. 3 instance(s) in account" },
  "ssh_key": { "ok": true, "message": "Found: ..." },
  "root_password": { "ok": true, "message": "Configured" }
}
{
  "servers": [
    {
      "id": "master-local",
      "host": "127.0.0.1",
      "port": 22,
      "user": "root",
      "sshKey": "",
      "maxCompanies": 3,
      "label": "Master Server (local)"
    },
    {
      "id": "contabo-auto-12345",
      "host": "169.58.60.22",
      "port": 22,
      "user": "root",
      "sshKey": "~/.ssh/id_ed25519",
      "maxCompanies": 3,
      "label": "Contabo Auto (VPS 12345)"
    }
  ]
}
DOCUMENTACION
23 / 33

El master-local  se inyecta automáticamente si no está presente en el archivo.
Capacity Service (capacity-service.ts )
SSHCapacityService  cuenta contenedores oc-*  ejecutándose en cada servidor:
En caso de fallo SSH, retorna available: 0  (trata el servidor como lleno, estrategia
conservadora).
Capacity Guard (capacity-guard.ts )
Compartido entre ambos flujos. El cálculo computeCapacities  toma el máximo entre el
conteo SSH y los deploys in-memory pending/provisioning para evitar double-counting:
ensureAutoProvision  dispara auto-provisioning cuando totalAvailable <=
AUTO_PROVISION_THRESHOLD  (default 1) y no hay un provision ya en curso.
VPS Scheduler (vps-scheduler.ts )
First-fit scheduler: itera los servidores en orden, retorna el primero con available > 0 .
Si ninguno tiene capacidad, retorna NO_CAPACITY .
VPS Provisioner (vps-provisioner.ts )
Prepara un VPS remoto para recibir deployments. Ejecuta checks secuenciales:
Usa un Set  interno (prepared ) para cachear servidores ya verificados.
Deploy Remoto (deployment-executor.ts )
Local: docker ps --filter "name=oc-" --format "{{.Names}}" | wc -l
Remoto: Mismo comando ejecutado vía execRemote()  sobre SSH
Puertos usados: docker ps  parseado con regex \d+(?=->18789)  para evitar
colisiones
cap.running = Math.max(cap.running, pendingInMemory);
cap.available = Math.max(0, cap.max - cap.running);
1. SSH: echo ok  vía execRemote()
2. Docker: Si falta, instala desde el repo oficial (apt-get, GPG key, systemd enable)
3. Buildx: Instala docker-buildx-plugin  si falta
4. Compose: Verifica standalone → plugin → crea wrapper script si solo existe el plugin
5. Imagen: Verifica docker image inspect openclaw-base:latest . Si falta, copia
Dockerfile , docker-entrypoint.sh , build-base-image.sh  vía SCP y ejecuta el
build
DOCUMENTACION
24 / 33

deployViaSSH() :
cleanupRemote()  — best-effort: docker compose down --remove-orphans  + rm -rf
/tmp/<projectName>
SSH y Sudo (sudo-utils.ts )
Tres funciones core, todas con fallback key → password:
execRemote(server, command) :
tarCopy(server, localDir, remoteDir) :
scpRemote(server, localPath, remotePath) : Legacy, mantenido pero los deploys usan
tarCopy .
10. Auto-Provisioning Contabo
El sistema puede adquirir automáticamente nuevos VPS de Contabo cuando la capacidad
total de la flota cae por debajo del umbral. Esto incluye mecanismos de seguridad financiera
para evitar compras duplicadas.
Ciclo de vida completo
El flujo de auto-provisioning se ejecuta en 11 pasos:
1. Verifica/prepara el VPS remoto
2. Limpia y crea directorio staging en /tmp/<projectName>
3. tarCopy()  — streaming tar sobre SSH
4. sed  remoto — reescribe paths de volúmenes a relativos
5. Ejecuta docker compose -p <projectName> up -d  con env vars
Local: Base64-encode → base64 -d | bash
SSH key: ssh -i <key> -p <port> user@host "echo '<b64>' | base64 -d | bash
2>&1"
SSH password: Mismo via sshpass -e  con env var SSHPASS
Auto-instala sshpass  si falta (apt → dnf → yum)
Timeout: 120s
tar -C localDir -cf - . | ssh ... "mkdir -p remoteDir && tar -C remoteDir 
-xf -"
1. Detonante: el capacity guard detecta slots libres ≤ AUTO_PROVISION_THRESHOLD .
DOCUMENTACION
25 / 33

Rama de fallo: si la instancia entra en estado terminal (error, apagada, etc.) o el SSH
provisioning falla, se ejecuta cancelInstance()  (best-effort) y se limpia el marker → la
flota queda sin registrar la VPS incompleta.
Marker de seguridad (data/auto-provisioning.json )
Escrito inmediatamente después de createInstance()  exitoso. Contiene:
Propósito: Mutex persistente que previene comprar una segunda VPS si el proceso muere
a media provisión (facturación duplicada).
Escenarios de manejo:
Contabo Client (contabo-client.ts )
Cliente REST completo para la API de Contabo:
2. Guardia del marker: si data/auto-provisioning.json  existe, ya hay una provisión
en curso → se bloquea (evita la doble compra).
3. Credenciales: si las credenciales de Contabo no están configuradas, se aborta (revisar
.env ).
4. SSH key: si ~/.ssh/id_ed25519  no existe, se genera una ed25519.
5. Secrets: se suben la SSH key y la password como secrets en Contabo.
6. Creación: POST /v1/compute/instances  crea la VPS.
7. Marker: se escribe data/auto-provisioning.json  inmediatamente después del
createInstance()  exitoso.
8. Polling: se consulta el estado de la instancia cada 10 s (máx. 60 intentos ≈ 10 min).
9. Espera: con la instancia running , se esperan 5 min por la propagación de la SSH key.
10. SSH provisioning: con reintentos cada 15 s (máx. 30 min) se prepara el VPS.
11. Registro y cierre: al completar el SSH provisioning se registra la VPS en vps-
servers.json  y se limpia el marker → VPS lista para aceptar deploys.
{
  "instanceId": 12345,
  "displayName": "contabo-auto-12345",
  "startedAt": 1724700000000,
  "status": "in_progress"
}
checkAndTrigger() : Si el marker existe, no procede
resumePendingProvision()  (en startup): Si la instancia está running, retoma el SSH
provisioning. Si la instancia murió, limpia el marker
Error post-creación: cancelInstance()  (API best-effort) + limpiar marker
DOCUMENTACION
26 / 33

Operación Método HTTP Endpoint
Auth (OAuth2) POST /auth  (OpenID Connect)
Listar instances GET /v1/compute/instances
Obtener instance GET /v1/compute/instances/<id>
Crear instance POST /v1/compute/instances
Cancelar instance DELETE /v1/compute/instances/<id>
Crear secret POST /v1/secrets
Listar secrets GET /v1/secrets
Cache de secrets: data/contabo-secrets.json  mapea nombre → secretId para evitar
re-uploads.
DRY_RUN mode: Cuando DRY_RUN=true , todos los métodos retornan datos simulados
(fake tokens, fake instance IDs, fake IPs). El SSH provisioning se prueba contra un VPS
existente real.
Parámetros de VPS
Parámetro Default Descripción
CONTABO_VPS_PRODUCT_ID V91 Tier del VPS
CONTABO_VPS_REGION EU Región de datacenter
CONTABO_VPS_PERIOD 1 Período de facturación (meses)
CONTABO_VPS_ROOT_PASSWORD — Debe cumplir patrón Contabo (≥8 chars, 
upper+lower, 1 dígito + 2 specials o 3 dígitos 
+ 1 special)
Guardian periódico
En server.ts , un setInterval  cada 5 minutos ejecuta
checkCapacityAndProvision('guardian') , pero solo si deployments.countActive() >
0 . Esto previene comprar VPS ociosos cuando no hay demanda.
11. Estado y Persistencia
Archivos de estado
DOCUMENTACION
27 / 33

Archivo Formato Contenido Escritor
data/deployments.json Array JSON Registros de 
deploy 
(status, 
timestamps, 
metrics, logs)
DeploymentSto
data/deployments/<id>.log JSONL Una línea por 
evento con 
timestamp, 
level, phase, 
message, 
duration
logger.ts
data/vps-servers.json { servers: 
VPSServerConfig[] 
}
Inventario de 
VPS workers
ContaboAutoPr
data/auto-
provisioning.json
Objeto JSON Marker mutex 
de 
provisioning
ContaboAutoPr
data/auto-provision.log Texto append-only Audit trail de 
decisiones de 
provisioning
ContaboAutoPr
data/contabo-secrets.json { "nombre": 
secretId }
Cache de IDs 
de secrets de 
Contabo
ContaboClient
data/agents/<companyId>/ Directorios DNA 
markdown + 
openclaw.json 
+ docker-
compose.yml
provisionComp
DeploymentStore (deployment-store.ts )
Map<string, DeploymentRecord>  en memoria con persistencia debounced (1 segundo) a
disco.
interface DeploymentRecord {
  id: string;
  companyId: string;
  targetServerId?: string;
  status: 'pending' | 'provisioning' | 'ready' | 'failed' | 'stale';
  url?: string;
  error?: string;
  metrics?: {
DOCUMENTACION
28 / 33

Métodos clave:
Reconciliación
En startup: reconcileDeployments()  itera todos los deploys con status: 'ready'  y
verifica si el contenedor Docker sigue corriendo (local o vía SSH a VPS remoto).
Contenedores muertos se marcan como stale .
Cada 5 minutos: Mismo mecanismo via setInterval .
In-memory state
Estado Tipo Propósito
DeploymentStore.store Map<string, 
DeploymentRecord>
Store 
autoritativo
en memori
reservedPorts Map<string, 
Set<number>>
Puertos 
asignados 
deploys 
remotos en
vuelo
ContaboAutoProvisioner.provisioningInProgress boolean Mutex in-
memory 
contra 
    totalMs: number;
    phases: Record<string, number>;  // { dna: 1200, config: 800, ... }
  };
  timestamps: {
    created: number;
    provisioning?: number;
    ready?: number;
    failed?: number;
  };
  logs: { phase: string; duration: number; level: string; message: string 
}[];
}
countActive() : Cuenta pending  + provisioning  (usado por capacity guard para
evitar compras ociosas)
countActiveByServer(serverId) : Conteo por servidor (evita double-counting)
markStale(id, reason) : Usado por reconciliación
loadFromDisk() : En startup, descarga failed  records con >7 días de antigüedad
DOCUMENTACION
29 / 33

Estado Tipo Propósito
provisions 
concurrent
ContaboAutoProvisioner.secretIdCache Map Cache de 
IDs de 
secrets de 
Contabo
VPSProvisioner.prepared Set Servidores
ya 
verificados
(skip re-
check)
ContaboClient.token TokenData Token 
OAuth 
cacheado 
con 
expiración
12. Scripts y Operaciones
scripts/build-base-image.sh
Construye la imagen openclaw-base:latest  derivada de
ghcr.io/openclaw/openclaw:latest .
Pasos:
Debe ejecutarse: En el host local y en cada VPS worker después de provisionarlo.
scripts/provision-vps.sh <IP> <password>
Provisionamiento idempotente de un VPS worker manual.
bash scripts/build-base-image.sh
1. docker pull ghcr.io/openclaw/openclaw:latest
2. Detecta arquitectura ($(uname -m)  → amd64  o arm64 )
3. docker build -t openclaw-base:latest .  (usa el Dockerfile raíz)
4. Tag adicional: openclaw-base:<version>
bash scripts/provision-vps.sh 1.2.3.4 "MiPassword123!"
DOCUMENTACION
30 / 33

6 pasos:
Para registrar el VPS: Agregar entrada manual a data/vps-servers.json  después de
ejecutar este script.
scripts/measure-launch.sh
Benchmark del pipeline Flujo A. Envía payloads ContratoAvrilSchema , hace poll hasta
ready , y reporta métricas por fase.
Salida: min/avg/max por cada fase (dna, config, compose-gen, docker-up, healthcheck) y
total.
scripts/cleanup-orphans.sh
Prune de contenedores oc-*  unhealthy o exited, pensado para cron (domingos 3:00 AM).
Configuración:
Monitoreo
Logs en tiempo real:
1. Setup de SSH key (genera ed25519 si falta, copia vía sshpass /ssh-copy-id )
2. Copia Dockerfile , docker-entrypoint.sh , build-base-image.sh  al VPS
3. Valida/instala Docker desde repo oficial
4. Valida/instala docker-compose (standalone → plugin wrapper → fresh install)
5. Construye openclaw-base:latest  en el VPS
6. Limpieza de archivos temporales
bash scripts/measure-launch.sh [repeticiones]  # Default: 3
bash scripts/cleanup-orphans.sh
Edad mínima del contenedor: 30 minutos (evita falsos positivos durante startup)
Failing streak mínimo: 10 health checks fallidos consecutivos
Solo remueve contenedores con exit code != 0 o unhealthy confirmado
# Todos los logs del Master Server
npm run dev
# Logs JSONL de un deploy específico
cat data/deployments/<deploymentId>.log | jq .
DOCUMENTACION
31 / 33

Estado de deploys:
Contenedores Docker:
Troubleshooting
Problema Causa probable Solución
503 sin capacidad Todos los VPS al 
máximo
Verificar data/vps-servers.json , 
incrementar maxCompanies , o auto-
provisioning debería activarse
Healthcheck timeout 
180s
OpenClaw no 
levanta
docker logs oc-<companyId>  para 
ver errores del entrypoint
SSH connection refused VPS apagado o 
firewall
Verificar estado en Contabo 
dashboard, ufw status  en el VPS
IDEA_NO_DISPONIBLE  
(409)
Idea ya adquirida 
en RAG
Elegir otro UUID
Auto-provisioning no 
compra
DRY_RUN=true  o 
credenciales 
faltantes
Verificar .env  y GET 
/api/contabo/status
Puerto en uso Colisión con deploy 
anterior
El scheduler detecta puertos usados, 
pero verificar docker ps  manualmente
stale  deployment Contenedor 
detenido 
externamente
Verificar docker ps -a , reiniciar 
manualmente o redeploy
Seguridad
# Audit trail de auto-provisioning
tail -f data/auto-provision.log
# Listar todos los deploys
curl -s localhost:3000/api/companies/<deploymentId> | jq .
# Estado de Contabo
curl -s localhost:3000/api/contabo/status | jq .
docker ps --filter "name=oc-"
docker logs -f oc-<companyId>
docker inspect --format='{{.State.Health.Status}}' oc-<companyId>
.env : Contiene todos los secrets (NVIDIA, Contabo, Telegram). Nunca commitear.
DOCUMENTACION
32 / 33

secrets/private_key.pem : Key RS256 para JWT del RAG client. Gitignored.
data/ : Todo el estado runtime es gitignored.
Contabo password: Debe seguir el patrón de Contabo (≥8 chars, upper+lower,
combinación de dígitos y specials). Si no cumple, createSecret()  retorna 400.
SSH: Key-based auth preferido, password fallback vía sshpass . La key se auto-genera
en ~/.ssh/id_ed25519  si no existe.
DRY_RUN: Cuando DRY_RUN=true , no se hacen llamadas reales a Contabo. Useful
para testing sin costo.
UFW: Se abre/cierra dinámicamente por cada deploy. Cleanup elimina la regla al fallar.
container user: Contenedores corren como root  (0:0) para acceso a workspace files.
DOCUMENTACION
33 / 33