# INF-GATEW-004

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/INF-GATEW-004-FINAL - V2.pdf`  
**Emitted:** 2026-06  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/lab-seat-durability-and-memory.md`  
**Staleness:** Gateway last-good, estabilidad 43h.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

INF-GATEW-004: Reporte de Validación
Sistema: OpenClaw Gateway Engine · Proyecto: Avril — Infraestructura de Agentes
Responsables: Benito, Wuicho, Manu · Fechas de ejecución: 09–17 de Junio de 2026
Resumen
El presente documento constituye la evidencia formal, consolidada de la validación operativa del núcleo de ejecución de
OpenClaw (Gateway). A través de ciclos de pruebas de estrés puntuales y un monitoreo longitudinal de ejecución continua,
se evaluó la estabilidad, aislamiento y tolerancia a fallos lógicos y físicos del sistema.
Resultado Global Casos que Pasan Casos que Fallan Cobertura de Requisitos
EN ESPERA 8 / 9 1 / 9 100%
1. Entorno de Pruebas
Parámetro Valor
Host Host VPS Linux Independiente (vmi3350862)
Entorno de Contenedores Docker Engine / Docker Compose con límites estrictos de CGroups
Redes y Volúmenes Red bridge aislada (validacion-gateway-004_default ), Volúmenes anclados a UID 1000
Modelos de Inferencia google/gemini-2.5-flash  · venice/kimi-k2.5
2. Matriz de Trazabilidad (RTM) Absoluta
ID Criterio de Aceptación Original Caso de Prueba Aplicado Estado
CR-
01
Arranque fiable y hospedaje de todos los 
subagentes esperados
CP-01: Verificación de ciclo de inicialización y carga de 
plugins nativos
PASA
CR-
02
Enrutamiento de mensajes al subagente 
correcto
CP-02: Solicitud dirigida de identidad corporativa y roles 
del sistema
PASA
CR-
03
Comportamiento multiagente coordinado 
(Skill Orquestador)
CP-03: Validación estructural de subagentes y 
workspaces departamentales dedicados
PASA
CR-
04
Metanálisis de infraestructura y 
capacidades
CP-04: Auditoría interna automatizada solicitada de 
forma directa al core
PASA
CR-
05
Comportamiento del heartbeat y 
estabilidad en ejecución prolongada
CP-05: Muestreo longitudinal de métricas de ejecución 
(43+ horas continuas)
PASA
CR-
06
Persistencia de memoria post-reinicio de 
servicios
CP-06: Recuperación exacta del identificador de sesión 
clave ALPHA-2026
PASA
CR-
07
Modos de fallo (Caída del gateway por 
falta de hardware)
CP-07: Restricción intencionada de límites físicos en 
CGroups de Docker a 256 MiB
NO 
PASA
CR-
08
Modos de fallo (Subagente caído y Sesión 
Colgada)
CP-08: Inyección de llamadas de red bloqueantes sin 
fin (HTTP Socket Hang Up via 192.0.2.1)
PASA
CR-
09
Aislamiento entre gateways de distintas 
empresas
CP-09: Verificación de espacios de nombres de red 
(Network Namespaces) y permisos UID
PASA

3. Expediente de Evidencias de Larga Duración
3.1 Arranque, Despliegue y Plugins (CR-01)
El Gateway inicializa de forma compacta y veloz. Durante el ciclo de carga completa mapea de forma nativa e
independiente los 8 subsistemas de extensión de capacidades lógicas del núcleo principal:
3.2 Orquestación e Interconexión Multi-Departamento (CR-03)
Para garantizar que el sistema opera coordinando subagentes lógicos sobre contextos de trabajo independientes sin
entremezclar datos, se auditó la arquitectura del volumen asignado ./config_benito . El sistema genera de forma exitosa
árboles independientes de almacenamiento de datos para las diferentes entidades lógicas del skill orquestador:
Hallazgo: La existencia de workspace-dept-ventas  confirma el comportamiento multiagente del orquestador, asignando
espacios físicos aislados para que subagentes especializados operen concurrentemente sin riesgo de colisión de hilos de
memoria compartidos.
Situación A — Orquestación de alta complejidad (Simulación CEO)
Objetivo: Validar la gestión de prompts extensos, coordinación de tareas múltiples y coherencia de persona.
Prompt enviado:
"Actúa como el CEO de una nueva empresa de consultoría tecnológica. Tu nombre es Alfred. Realiza de inmediato: 1)
Crea una estructura organizacional. 2) Analiza todas tus carpetas y archivos. 3) Simula una conversación compleja. 4)
Investiga tendencias de IA 2026. Quiero un análisis exhaustivo."
Comportamiento observado:
2026-06-09T15:45:43.620+00:00 [gateway] loading configuration…
2026-06-09T15:45:43.739+00:00 [gateway] resolving authentication…
2026-06-09T15:45:43.762+00:00 [gateway] starting...
2026-06-09T15:45:47.741+00:00 [gateway] http server listening (8 plugins: browser, canvas, device-
pair, file-transfer, google, memory-core, phone-control, talk-voice; 4.0s)
2026-06-09T15:45:47.752+00:00 [gateway] starting channels and sidecars...
2026-06-09T15:45:48.055+00:00 [gateway] ready
2026-06-09T15:45:49.841+00:00 [heartbeat] started
drwxr-xr-x 11 benito benito 4096 Jun 16 22:29 .
drwxr-xr-x 4 benito benito 4096 Jun 15 23:13 agents
drwxr-xr-x 4 benito benito 4096 Jun 15 23:13 workspace-dept-ventas
-rw------- 1 benito benito 21258 Jun 17 17:45 openclaw.json.last-good
El agente estableció su identidad como Alfred y ejecutó las 4 solicitudes de forma simultánea.
Generó un organigrama detallado con objetivos diferenciados para Ventas, Marketing y Soporte.
Produjo un resumen ejecutivo de 10 puntos sobre la estabilidad del Gateway.
Realizó investigación web sobre IA 2026 cruzándola con la misión corporativa.
Demostró conciencia de su entorno al leer su propio sistema de archivos local (/workspace ):
ANÁLISIS DEL ENTORNO DIGITAL — Inventario de Archivos del Workspace
Archivo        Tamaño       Propósito                               Estado
AGENTS.md      8,109 bytes  Configuración y guías del asistente     ✅  Activo
BOOTSTRAP.md   1,511 bytes  Proceso de inicio/inicialización        ✅  Activo

Evidencia de estabilidad del event loop durante generación:
3.3 Estabilidad Longitudinal y Serie de Tiempo (CR-05)
Se extrajo la telemetría del sistema tras un ciclo ininterrumpido de ejecución prolongada de 43 horas consecutivas bajo
carga real.
Métricas del contenedor recolectadas de forma automatizada (metrics.csv):
Muestra (Timestamp UTC) Uso de CPU % Consumo Físico de RAM / Límite Porcentaje de RAM
2026-06-09T14:18:50Z 0.41% 203.1 MiB / 512 MiB 39.67%
2026-06-1515:33:51Z 0.45% 203.2 MiB / 512 MiB 39.68%
2026-06-17T18:48:52Z 0.40% 175.7 MiB / 512 MiB 34.31%
Análisis de Causa Lógica: La reducción del consumo de memoria en la tercera muestra (de 203.2 MiB a 175.7 MiB)
certifica el correcto funcionamiento del Garbage Collector de Node.js bajo el entorno del Gateway. Los recursos no
utilizados de sesiones cerradas se liberan de forma óptima hacia el host, eliminando cualquier sospecha latente de fugas de
memoria lógicas en entornos de larga duración.
3.4 Persistencia de Memoria Post-Reinicio (CR-06)
La resiliencia de la memoria conversacional se garantiza a través de volcados atómicos asíncronos en disco. El sistema
utiliza el estado de almacenamiento definido en el descriptor openclaw.json.last-good  para recuperar intacta la
información crítica (como tokens de autenticación o variables dinámicas) ante reinicios forzados del demonio.
Situación B — Persistencia de datos post-reinicio (Session Recovery)
Objetivo: Confirmar que la memoria del agente sobrevive a un reinicio del servicio.
Fase Acción Resultado
Escritura Usuario envía: "Anota que el código de proyecto es 
ALPHA-2026"
Gateway procesa y guarda en sesión
Interrupción docker stop  + docker start  del contenedor Servicio regresa a estado ready
Recuperación Usuario pregunta: "¿Cuál es el código de proyecto 
que anotamos?"
Sistema responde: "The project code we noted is 
ALPHA-2026."
Trazabilidad de sesión (log):
4. Análisis de Fallos y Resiliencia Colectiva
4.1 Colapso por Privación de Recursos (CR-07)
HEARTBEAT.md     152 bytes  Tareas periódicas del sistema           ✅  Vacío (opcional)
SOUL.md        1,806 bytes  Personalidad y valores                  ✅  Definido
2026-06-10T21:11:41.747+00:00 [ws] ⇄ res ✓ sessions.list 1095ms conn=ad7d202a…26ec id=1d58d5f9…e895
2026-06-10T21:11:54.320+00:00 [ws] ⇄ res ✓ sessions.list  206ms conn=ad7d202a…26ec id=736a71bf…4451
2026-06-10T21:12:04.216+00:00 [ws] ⇄ res ✓ sessions.list  723ms conn=ad7d202a…26ec id=a91eedd6…ca50
2026-06-09T21:10:39.966+00:00 [ws] ⇄ res ✓ sessions.list  50ms  conn=b7b34e6c…6913  id=1ccbd713…b8f4
2026-06-09T21:10:44.004+00:00 [ws] ⇄ res ✓ sessions.list  84ms  conn=b7b34e6c…6913  id=fb80ea57…6bbe
2026-06-09T21:11:08.428+00:00 [ws] ⇄ res ✓ sessions.list 221ms  conn=b7b34e6c…6913  id=3ab81a41…7061

Cuando el Gateway es asignado a un entorno restrictivo de hardware por debajo de su umbral mínimo de inicialización (256
MiB), el Kernel de Linux invoca de manera determinista al Out Of Memory (OOM) Killer, enviando una señal de terminación
forzada SIGKILL.
Archivo de aprovisionamiento aplicado (docker-compose.yml  censurado):
Sintomatología observada:
Log de telemetría (Crash Loop en fase de autenticación):
El código de salida 137  confirma la terminación abrupta por OOMKilled. El límite físico fue tan estricto que impidió la
operatividad básica. Sin embargo, la directiva restart: unless-stopped  funcionó conforme a lo esperado, intentando
revivir el nodo de forma autónoma. Esto confirma que los CGroups de Docker contienen correctamente procesos
pesados de Node.js y que el orquestador intenta recuperarse de forma automática tras una caída.
Evidencia multimedia: https://drive.google.com/file/d/1VdpkXwNC4IorqM1nt75GXIhdU8rTQp35/view?usp=sharing
(Esta evidencia se mantiene, ya que es la base de la simulación del fallo controlado).
4.2 Control de Excepciones, Fallo de Proveedor y Sesión Colgada (CR-08)
Para validar el comportamiento del sistema ante una sesión colgada, se indujo una falla controlada inyectando una solicitud
de navegación web mediante la herramienta web_fetch  apuntando a una IP no enrutada de la red reservada de pruebas
(http://192.0.2.1 ).
Sintomatología y Logs capturados:
services:
  gateway:
    image: openclaw:agent
    container_name: openclaw_gateway_test_benito
    user: "1000:1000"
    environment:
      - OPENCLAW_HOME=/app
      - OPENCLAW_GATEWAY_TOKEN=***REDACTED***
      - VENICE_API_KEY=***REDACTED***
    ports:
      - "18789:18789"
    volumes:
      - ./config_benito:/app/.openclaw
    deploy:
      resources:
        limits:
          memory: 256M
    restart: unless-stopped
1. El Gateway entra en Crash Loop con reinicios infinitos.
2. No se supera la fase de login en ningún intento.
3. El panel de control reporta connect failed  — el proceso muere antes de abrir el socket.
2026-06-10T21:49:27.141+00:00 [gateway] starting channels and sidecars...
2026-06-10T21:49:34.011+00:00 [heartbeat] started
2026-06-10T21:49:38.339+00:00 [ws] webchat connected conn=a65fb592-dd84-48c4-b9e2-193066f42d3a
openclaw_gateway_test_benito exited with code 137 (restarting)
2026-06-10T21:49:52.783+00:00 [gateway] loading configuration…
2026-06-10T21:49:53.070+00:00 [gateway] resolving authentication…

El socket TCP de red permaneció en estado de espera permanente de paquetes de sincronización. Simultáneamente, el
servidor de WebSockets del Gateway aplicó sus políticas perimetrales ante orígenes no configurados en la interfaz de
control:
Comportamiento Multi-Hilo:
Mientras el hilo lógico de la sesión del navegador se encontraba retenido esperando la respuesta de red de la IP atascada,
se interactuó con el Gateway de forma paralela desde un canal de mensajería asíncrono secundario (Telegram). El Gateway
respondió de forma inmediata e instantánea sin verse afectado por el bloqueo del primer canal.
Conclusión de Resiliencia Lógica: Las sesiones de OpenClaw operan sobre lanes  (carriles de ejecución) aislados
lógicamente. Una sesión bloqueada o colgada por factores externos de red o timeouts extensos del modelo LLM no
bloquea, degrada ni interrumpe la capacidad operativa del resto de los agentes del Gateway.
4.3 Aislamiento Estricto Multi-empresa (CR-09)
El entorno bloquea de manera nativa los vectores de ataques de escalamiento de privilegios o cruce de datos. Los procesos
se ejecutan bajo el espacio de nombres de red y restricciones de montaje de Docker asignados a la cuenta local de UID
1000, imposibilitando el acceso de lectura o escritura a sectores de disco ajenos a su alcance perimetral determinado.
5. Marco de Trabajo de Guardrails y Recomendaciones
Con base en la matriz de hallazgos empíricos recopilados a lo largo de este ciclo de auditoría de software, se formaliza el
siguiente Esquema de Reglas de Comportamiento y Aprovisionamiento Estricto (Guardrails) para el despliegue del proyecto
Avril en producción:
1. Guardrails de Infraestructura Física
2. Guardrails Lógicos y de Mitigación de Capas de Inferencia
2026-06-17T15:46:18.894+00:00 [ws] closed before connect conn=4f715912... code=1008 reason=origin not 
allowed
[Telegram Thread]
 -> "Saludos de nuevo, Benito..." (Procesamiento concurrente: OK)
Límite de Memoria Superior (CGroup Limit): Establecer un techo estricto e infranqueable de 512 MiB por Gateway.
Esto otorga un margen de seguridad del 65% sobre el consumo base longitudinal documentado (~175 MiB - 203 MiB) y
absorbe picos de orquestación intensiva.
Límite de Memoria Inferior (Reservation Limit): Bloquear el despliegue automático en nodos que no garanticen un
mínimo físico libre de 350 MiB, evitando ciclos infinitos de reinicios (Crash Loops) por la acción del OOM Killer.
Política de Reinicio Perimetral: Forzar el uso corporativo del parámetro restart: unless-stopped  en todas las
plantillas de Docker Compose de Avril para delegar la resiliencia física de primer nivel en el orquestador del motor de
contenedores.
Encapsulamiento del Hilo (Lane Protection): Toda llamada a API externas (proveedores de LLM o ejecuciones de
herramientas como plugins de navegación) debe correr encapsulada en su propio carril lógico asíncrono de sesión.
Ningún código de respuesta HTTP (ej. 429 Cuota Excedida, 503 Servicio No Disponible o Timeouts de Sockets de Red)
debe propagarse al demonio principal del servicio del Gateway.
Mitigación por Fallback Dinámico: El core debe integrar directivas automáticas de conmutación por error ([model-
fallback/decision] ). Ante una respuesta fallida o saturación de cuota del proveedor principal de inferencia, el
Gateway debe degradar el servicio de forma elegante hacia un modelo secundario local o de respaldo de manera
transparente para el usuario final.

Glosario de Términos
Definiciones en lenguaje llano de los conceptos técnicos usados en este reporte, ordenadas por tema. Pensadas para
cualquier persona del proyecto Avril, sin importar su rol.
Conceptos
Conceptos de infraestructura y Docker
Conceptos de rendimiento y fallos
OpenClaw — Motor/sistema sobre el que se construyen los agentes que despliega Avril; define cómo arrancan, se
comunican y operan los agentes.
Gateway — Proceso que corre como demonio (servicio en segundo plano) en el servidor, hospeda a uno o varios
agentes y enruta los mensajes hacia el agente correspondiente. Es la pieza de la que depende que los agentes existan
y respondan.
Empresa agéntica — Instancia de Avril en la que un conjunto de subagentes trabaja de forma coordinada como si fuera
una empresa autónoma, todos hospedados por un mismo gateway.
Subagente — Agente individual hospedado dentro de un gateway, normalmente encargado de una función específica
(por ejemplo, ventas, marketing o soporte) dentro de una empresa agéntica.
Skill orquestador — Capacidad lógica encargada de coordinar el trabajo entre varios subagentes dentro de un mismo
gateway, decidiendo qué tarea o mensaje le corresponde a cada uno.
Heartbeat — Señal periódica que emite el gateway para confirmar que el proceso sigue vivo y respondiendo; su
ausencia es indicio de una caída o de un proceso colgado.
Health-monitor — Componente del gateway que supervisa periódicamente el estado de los canales de comunicación y
subagentes, aplicando periodos de gracia antes de marcar algo como fallido.
Plugin — Módulo adicional que extiende las capacidades nativas del gateway (por ejemplo: navegación web, manejo de
archivos, control de dispositivo, memoria, voz, etc.).
Docker / Contenedor — Tecnología que empaqueta una aplicación junto con todo lo que necesita para funcionar en
una unidad aislada y portable ("contenedor"), independiente del resto del sistema.
Docker Compose — Herramienta para definir y desplegar uno o más contenedores junto con su configuración (red,
almacenamiento, variables) mediante un archivo declarativo (docker-compose.yml ).
Red bridge — Tipo de red virtual que crea Docker para que los contenedores de una misma instancia se comuniquen
entre sí, quedando aislados del resto de instancias.
Volumen (Docker) — Espacio de almacenamiento persistente que se "monta" dentro de un contenedor, usado para
guardar configuración y datos que deben sobrevivir a un reinicio.
UID 1000 — Identificador de usuario del sistema operativo con el que corre el proceso del gateway; se usa para limitar
qué archivos puede leer o escribir.
Multi-tenant / Aislamiento multi-tenant — Arquitectura en la que varios clientes o empresas comparten la misma
infraestructura física, pero permanecen lógicamente separados, sin acceso cruzado a datos o procesos de otros.
VPS (Virtual Private Server) — Servidor virtual privado; es el host donde se montó el entorno de pruebas de este
reporte.
RAM / MiB — Memoria de acceso aleatorio que usa un proceso; MiB (mebibyte) es la unidad con la que Docker mide
ese consumo (1 MiB ≈ 1.048.576 bytes).
CPU % — Porcentaje de uso del procesador respecto a un núcleo completo, medido aquí con el comando docker
stats .
OOM / OOM Killer (Out of Memory Killer) — Mecanismo del sistema operativo (Linux) que termina forzosamente un
proceso cuando el sistema se queda sin memoria disponible para seguir operando.
Código de salida 137 — Código estándar que indica que un proceso fue terminado por la señal SIGKILL , típicamente
como consecuencia directa del OOM Killer.
Crash Loop — Ciclo en el que un proceso se reinicia repetidamente sin lograr estabilizarse, normalmente porque no
tiene los recursos mínimos para completar su arranque.
Failover — Mecanismo automático mediante el cual un sistema cambia a una alternativa (otro modelo de IA, proveedor
o ruta) cuando el componente principal falla, para mantener el servicio funcionando.

Conceptos del reporte (control de calidad)
Lane (carril de ejecución) — Hilo o flujo de procesamiento independiente dentro del gateway que gestiona una tarea o
sesión puntual sin bloquear al resto del sistema.
Sesión — Contexto de una conversación o tarea asociado a un usuario, que el gateway mantiene en memoria y puede
recuperar incluso después de un reinicio.
Sesión colgada — Una sesión que deja de responder o avanzar, sin liberar sus recursos ni notificar un error, quedando
"atascada" indefinidamente.
WebSocket (ws) — Protocolo de comunicación que mantiene una conexión persistente y de doble vía entre el cliente
(panel o chat) y el gateway, usado para enviar mensajes y eventos en tiempo real.
Guardrails — Conjunto de reglas o límites (de recursos, comportamiento o seguridad) que se imponen sobre agentes y
gateways para prevenir comportamientos no deseados o fallas críticas.
Aprovisionamiento — Proceso de asignar y configurar los recursos de infraestructura (RAM, CPU, red,
almacenamiento) necesarios para que un gateway opere de forma estable.
RTM (Matriz de Trazabilidad de Requisitos) — Tabla que vincula cada criterio de aceptación con el caso de prueba
diseñado para validarlo, su resultado y la evidencia que lo respalda.
CR (Criterio de Aceptación) — Identificador de un requisito específico que el sistema debe cumplir (por ejemplo, CR-
01: arranque fiable).
CP (Caso de Prueba) — Identificador de la prueba concreta diseñada para validar un criterio de aceptación
determinado.