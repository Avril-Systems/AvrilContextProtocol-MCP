# ESTUDIO-OPENCLAW-004

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/REPORTE_ESTUDIO-OPENCLAW-004.pdf`  
**Emitted:** 2026-06-15  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/lab-seat-durability-and-memory.md`  
**Staleness:** Soul/memory/skills en OpenClaw 2026.6.1.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

Estudio de Capacidades y Funcionalidades de OpenClaw
Información General
Versión OpenClaw: 2026.6.1 (2e08f0f), Responsables: Edwin, Jose Luis,
Fecha de cierre: 2026-06-15, Entorno de prueba: VPS vmi3350862  — Docker
Usuario del proceso: uid=1000
1. Componentes Core
1.1 Soul (SOUL.md)
Definición: El SOUL.md  define la identidad, personalidad y reglas de comportamiento de un agente. Opera como el
"sistema de valores" que el LLM recibe en cada sesión.
Ubicaciones Validadas
Ubicación Alcance Descripción
/app/.openclaw/workspace/SOUL.md Global Soul por defecto para todos los agentes del gateway
/app/.openclaw/agents/<id>/agent/SOUL.md Por agente Soul específico que sobreescribe al compartido
Hallazgo Clave
El agente main  no tenía SOUL.md propio al momento de la instalación. Se creó uno personalizado durante esta
validación:
Contenido del SOUL personalizado:
1.2 Memory (MEMORY.md)
Definición: Sistema de memoria que persiste contexto entre sesiones a través de archivos Markdown en el workspace del
agente.
Hallazgos Principales
Aspecto Detalle
Creación No existe hasta la primera sesión activa — se genera automáticamente
Contenido Contexto, aprendizajes, preferencias del usuario
Perfil del usuario Almacenado en USER.md , actualizado por sesión
Historial Control de versiones git en /app/.openclaw/workspace/.git/
Rastreo Todos los cambios quedan registrados en el repositorio
 /app/.openclaw/agents/main/agent/SOUL.md
Identidad: CEO
Reglas: Solo delegar a subagentes de allowlist
Restricciones: No ejecutar acciones externas sin confirmación
Skills: taskflow , healthcheck

Estructura de Archivos por Agente
1.3 Skills (Capacidades)
Definición: Los skills amplían lo que el agente puede hacer más allá del LLM base. Se definen mediante un archivo
SKILL.md  que el agente lee como instrucciones de herramientas externas (CLIs, APIs, scripts).
Resultados de Validación
Skills Instalados
Skill Versión Fuente Aplicabilidad Avril
weather 1.0.0 ClawHub Validación básica (sin API key)
taskflow 1.1.1 ClawHub Orquestador CEO→Departamentos
healthcheck 1.0.2 ClawHub Auditoría de seguridad e instancias
Ubicación de Instalación
Modelo de Allowlist por Agente
Para instalar un skill exclusivo de un agente específico:
Ventajas:
Relevancia
El skill taskflow  es el candidato directo para el orquestador:
/app/.openclaw/workspace/
├── SOUL.md              # Identidad del agente
├── USER.md              # Perfil del usuario (se actualiza por sesión)
├── MEMORY.md            # Memoria diaria / largo plazo (se crea en primera sesión)
└── .git/                # Historial completo de cambios
Total disponible: 58 skills
Listos sin configuración: 13 skills
Instalados durante esta validación: 3 skills
/app/.openclaw/workspace/skills/<nombre>/
├── SKILL.md             # Instrucciones para el agente
├── _meta.json           # Metadatos de versión
├── skill-card.md        # Descripción pública
└── .clawhub/
    └── origin.json      # Trazabilidad del publisher
openclaw skills install <skill> --agent dept-ventas
Cada subagente solo accede a skills de su función
Ejemplo: Ventas puede usar CRM, pero NO healthcheck
Mayor control de seguridad y permisos
Tareas multi-paso con estado persistente en SQLite
Sincronización markdown ↔ DB

1.4 Gateway
Definición: El Gateway es el núcleo de enrutamiento y ejecución. Hospeda uno o varios agentes y enruta mensajes entre
ellos.
Configuración Validada
Integridad del Config
El gateway implementa un sistema de hashes (config-health.json ) que:
Heartbeat y Estabilidad
Estructura de Archivos por Agente
2. Multiagente — Prueba Validada
Coordina trabajo delegado a subagentes
Incluye protección contra path traversal (safeJoin() )
{
  "gateway": { 
    "mode": "local" 
  },
  "agents": {
    "defaults": {
      "model": { 
        "primary": "google/gemini-3.1-pro-preview" 
      }
    }
  }
}
Detecta modificaciones no autorizadas al openclaw.json
Registra hash SHA-256 y timestamps
Marca cambios sospechosos como lastObservedSuspiciousSignature
Sistema de heartbeat garantiza operatividad continua
Recuperación automática ante caídas de proceso
Crítico para procesos de larga duración (orquestación CEO→Departamentos)
/app/.openclaw/agents/
├── main/
│   ├── agent/
│   │   ├── SOUL.md                 # Identidad específica
│   │   ├── auth-profiles.json      # Credenciales del agente
│   │   ├── auth-state.json         # Estado de autenticación
│   │   └── models.json             # Modelos asignados
│   ├── plugins/                    # Providers (google, venice, etc.)
│   └── sessions/
└── dept-ventas/                    # Agente aislado
    ├── agent/
    └── sessions/

Se levantaron dos agentes en la misma instancia del gateway:
Configuración Levantada
Comando para Crear Subagente
Hallazgos del Comportamiento Multiagente
Aspecto Resultado Impacto
Aislamiento de workspace Cada agente tiene su propio directorio Datos aislados por agente
Modelos diferentes por agente CEO usa Gemini 3.1, Dept usa Gemini 2.5 Optimización de costo/capacidad
Simultaneidad N agentes en una sola instancia Escalabilidad horizontal
Enrutamiento Gateway configurable con bind Flexible por canal de entrada
Validación Directa
Este modelo valida completamente la arquitectura propuesta:
3. Seguridad y Aislamiento
3.1 Matriz de Hallazgos de Seguridad
Agentes ejecutando:
├── main (default)
│   ├── Workspace: $OPENCLAW_HOME/.openclaw/workspace
│   ├── Modelo: google/gemini-3.1-pro-preview
│   └── Reglas de enrutamiento: 0
│
└── dept-ventas
    ├── Workspace: $OPENCLAW_HOME/.openclaw/workspace-dept-ventas
    ├── Modelo: google/gemini-2.5-flash
    └── Reglas de enrutamiento: 0
openclaw agents add dept-ventas \
  --non-interactive \
  --workspace /app/.openclaw/workspace-dept-ventas \
  --model google/gemini-2.5-flash
Instancia Docker por Empresa
└── Gateway (1 por empresa)
    ├── Agente: main (CEO)
    │   ├── Modelo: Gemini 3.1 Pro (potente)
    │   └── Workspace: /app/.openclaw/workspace
    │
    ├── Agente: dept-ventas
    │   ├── Modelo: Gemini 2.5 Flash (económico)
    │   └── Workspace: /app/.openclaw/workspace-dept-ventas
    │
    └── Agente: dept-soporte (N agentes...)
        ├── Modelo: Gemini 2.5 Flash
        └── Workspace: /app/.openclaw/workspace-dept-soporte

Vector Estado Detalle Impacto
Usuario del proceso Seguro Corre como node  (uid=1000), no como root No hay escalada de privilegios
Privilegios del contenedor Seguro Privileged: false Contención efectiva
Capabilities extra Seguro CapAdd: []  — sin extras Superficie mínima
seccomp / AppArmor Riesgo SecurityOpt: []  — no configurado Requiere hardening
Acceso a /etc/passwd Riesgo El proceso puede leer fuera del workspace Requiere sandboxing
Acceso a /root Mitigado Denegado por permisos Unix Protección efectiva
Aislamiento de workspaces Seguro Permisos drwx------  por agente Separación a nivel Unix
Integridad del config Seguro SHA-256 del openclaw.json  monitoreado Detección de cambios
Rutas absolutas Riesgo Sin sandboxing estricto Requiere validación en skills
3.2 Análisis del Modelo de Aislamiento
Hallazgo clave: El workspace es el cwd  por defecto, no un sandbox estricto.
Confirmación Experimental
El proceso puede leer /etc/passwd , lo que indica:
Protección contra Path Traversal en Skills
El skill taskflow  implementa validación mediante safeJoin() :
Estado: Los skills de ClawHub incluyen esta protección. Sin embargo, skills personalizados podrían omitirla.
3.3 Recomendaciones
A. Nivel de Contenedor (Docker)
Tiene visibilidad del filesystem del contenedor
El aislamiento es a nivel de permisos Unix, no de namespace/seccomp
El mismo usuario (node ) puede potencialmente acceder a otros workspaces si conoce la ruta
function safeJoin(base, ...parts) {
  const resolved = path.resolve(base, ...parts)
  if (!resolved.startsWith(path.resolve(base) + path.sep)) {
    throw new Error(`Path traversal attempt detected: ${resolved}`)
  }
  return resolved
}
version: '3.8'
services:
  avril-empresa-a:
    image: openclaw:latest
    security_opt:
      - seccomp:./seccomp-openclaw.json    # Perfil syscalls restrictivo
      - no-new-privileges:true              # Sin escalada
    cap_drop:
      - ALL                                  # Eliminar todas capabilities
    read_only: true                          # Filesystem de solo lectura
    tmpfs:
      - /tmp                                 # Solo /tmp escribible en memoria

B. Nivel de Skills (Allowlist por Agente)
Comando seguro:
C. Aislamiento entre Empresas
Ventaja: Con estos ajustes, una instancia comprometida no puede afectar a otras instancias en el mismo host.
4. Modelos Soportados
Providers Configurados en Instancia de Prueba
Google Cloud (Directo)
Modelo Velocidad Costo Contexto Uso
gemini-2.5-flash Muy rápido Bajo 1M tokens Subagentes, respuestas rápidas
gemini-3.1-pro-preview Alto rendimiento Medio 1M tokens CEO, orquestación compleja
Venice (Proxy OpenAI-compatible)
    volumes:
      - /path/to/workspace:/app/.openclaw/workspace
Instalar skills por agente con --agent <id>  (no compartido)
Revisar SKILL.md  antes de instalar cualquier skill
Solo de publishers verificados en ClawHub
Para skills propios: implementar siempre safeJoin()
#  Instalar para agente específico (isolated)
openclaw skills install crm --agent dept-ventas
#  NO HACER: instalar en workspace compartido
openclaw skills install crm
Instancia Docker A (Empresa A)
└── Gateway + N agentes
    └── Workspace: /data/empresa-a
Instancia Docker B (Empresa B)
└── Gateway + N agentes
    └── Workspace: /data/empresa-b
Aislamiento a nivel de kernel: namespaces, cgroups, iptables
30+ modelos disponibles incluyendo:
Llama 3.3 70B — Código y análisis
Qwen3 235B — Multilíngüe avanzado
GPT-4o / GPT-5.x — Máxima capacidad
Grok 4.x — Creatividad y razonamiento
Gemini 3.x — Multimodal
Ventanas de contexto: 128K hasta 1M tokens según modelo
Costo en prueba: 0 (modo gratuito/API key propia)

Modelos Locales
OpenClaw también soporta modelos locales vía Ollama
5. Qué Cubre OpenClaw y Qué Hay que Construir
Cubierto Nativamente por OpenClaw
Componente Estado Implementación
Identidad por agente ✅ SOUL.md — CEO y subagentes con reglas propias
Memoria persistente ✅ MEMORY.md + git — contexto entre sesiones
Multiagente en instancia ✅ Validado: main  + dept-ventas  + N agentes
Allowlist de skills ✅ Flag --agent  en instalación
Skill orquestador ✅ taskflow  — tareas multi-paso con estado persistente
Multi-modelo por agente ✅ CEO en Gemini 3.1, subagentes en Gemini 2.5
Integridad del config ✅ SHA-256 del openclaw.json  en tiempo real
CLI automatizada ✅ Flag --non-interactive  en todos los comandos
Requiere Configuración Adicional (pero Existe)
Componente Estado Notas
Sandboxing estricto ⚠ El comando openclaw sandbox  existe pero no está activado
Enrutamiento por canal ⚠ Gateway soporta bind  (Telegram, WhatsApp, etc.) — requiere configuración
Inicialización MEMORY.md ⚠ Se crea en primera sesión — necesita onboarding por agente
6. Recomendaciones
1. Aislamiento de Filesystem entre Agentes
Todos los agentes corren como usuario node , así que pueden potencialmente leer workspaces de otros agentes.
Soluciones:
2. Perfil Seccomp para Producción
OpenClaw no provee un perfil seccomp listo. Necesario:
3. Monitoreo de config-health.json
El gateway detecta modificaciones pero no notifica. Necesario:
Recomendado: Instancia Docker por empresa (ya lo hace — aislamiento a nivel kernel)
Alternativa si Multi-empresa: Usuarios Unix distintos por agente o seccomp avanzado
# seccomp-openclaw.json
# Definir:
#  - Syscalls permitidos (open, read, write, etc.)
#  - Syscalls bloqueados (ptrace, execve no autorizado, etc.)
#  - Políticas por agente si es necesario
# Proceso que:
#  - Monitorea /app/.openclaw/config-health.json

#  - Detecta changes en lastObservedSuspiciousSignature
#  - Emite alertas a logging/monitoring (Sentry, DataDog, etc.)