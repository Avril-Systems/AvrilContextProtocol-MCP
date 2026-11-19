# INF-CAMBIOS-002

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/INF-CAMBIOS-002.pdf`  
**Emitted:** 2026-06  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/specs/lab-seat-durability-and-memory.md`  
**Staleness:** Documenta 1g/768 heap; prod puede usar 2.5g por commit 47f28d1.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

INF-CAMBIOS-002
INF-CAMBIOS-004: Registro de Modificaciones —
LaunchOpenClaw
Nota de actualización: Los límites de recursos aquí documentados (1 CPU / 2250 MB
RAM / 300 segundos de timeout / 768 MB heap ) siguen siendo los defaults que
aplica composer.ts  hoy. El modelo por defecto del Desktop/Avril pasó a
nvidia/nemotron-3-ultra-550b-a55b .
2.2 Optimización de Launch de Instancias (INF-DOKER-002)
Basado en el informe de medición de consumo INF-CONSUMO-003, se aplicaron las
siguientes optimizaciones:
2.2.1 docker-compose.yml  — Agente simple
Cambio Descripción
privileged: true  / cap_add: ALL  
comentados
Se eliminan privilegios innecesarios por 
seguridad
cap_add: SYS_ADMIN  agregado Único capability requerido por OpenClaw
NODE_OPTIONS  de 1024  → 768 Heap de Node.js ajustado según 
recomendación del informe
mem_limit: 1g , mem_reservation: 768m  
agregados
Límite de memoria basado en mediciones 
(pico ~770 MB)
cpus: "2.25"  agregado Límite de CPU  (2.25 cores)
pids_limit: 300  agregado Prevención de fork bomb
deploy.resources.limits  comentado No funcional en docker-compose 
standalone
healthcheck  agregado con HTTP check Verificación de salud del contenedor cada 
30s
2.2.2 src/composer.ts  — Composición de empresas
Cambio Descripción
memLimit  de 4096m  → 1g Límite de memoria reducido según 
mediciones reales
cpuLimit   2.25 Límite de CPU para perfil unificado (2.25 
cores)
INF-CAMBIOS-002
1 / 7

Cambio Descripción
Código del proxy.js comentado Se elimina proceso Node.js extra 
(18889→18789) que consumía ~50 MB 
RAM innecesariamente
Puerto cambiado de 18889  → 18789 Mapeo directo al puerto del gateway, sin 
proxy
command  simplificado: sin proxy.js , sin 
--allow-unconfigured
La configuración ya se pre-genera, no 
necesita parche adicional
NODE_OPTIONS  de 2048  → 768 Heap de Node.js ajustado
deploy.resources.limits  → 
mem_limit , cpus , pids_limit
Límites en formato standalone (funcional)
2.2.3 src/server.ts  — Backend
Cambio Descripción
Función waitForHealthy()  agregada Healthcheck polling con docker inspect  en 
lugar de docker logs -f
Timeout de readiness de 480s → 120s Reducción de 8 minutos a 2 minutos para dar 
error más rápido
Log streaming comentado, 
reemplazado por waitForHealthy()
Más confiable que string match sobre logs
Cleanup docker-compose down --
remove-orphans  en caso de fallo
Evita contenedores huérfanos si el launch falla
Flag containerLaunched  para cleanup 
condicional
Solo se limpia si el contenedor se lanzó 
exitosamente
Scope fix: companyBaseDir , 
projectName , containerLaunched  
movidas fuera del try
Las variables necesarias en el catch  ahora 
son accesibles (TypeScript no permite 
referenciar variables const/let  de otro 
bloque)
Funciones start() /end()  con objeto 
t  para medir cada fase del launch
Permite medir tiempos reales: inyección ADN, 
generación config, docker-compose up, 
healthcheck
2.2.4 scripts/cleanup-orphans.sh  (NUEVO)
Script de mantenimiento para limpiar contenedores oc-*  en estado unhealthy o Exited.
Puede ejecutarse manualmente o via cron:
# Ejecución manual
bash scripts/cleanup-orphans.sh
INF-CAMBIOS-002
2 / 7

2.2.5 Imagen Base Reutilizable (Criterio #3 INF-DOKER-002)
Se creó una imagen Docker derivada que pre-construye la estructura necesaria para que el
launch solo inyecte parámetros específicos de la empresa vía volúmenes, eliminando el
overhead del onboard  en caliente y del shell scripting en el command .
Dockerfile  (NUEVO)
Imagen derivada de ghcr.io/openclaw/openclaw:latest :
docker-entrypoint.sh  (NUEVO)
Entrypoint que maneja tres casos:
Subcomando Acción
gateway node openclaw.mjs gateway  (app principal)
onboard  / devices  / dashboard node dist/index.js <cmd>  (CLI tools)
Otros Pasa directo al entrypoint original
scripts/build-base-image.sh  (NUEVO)
Script de build con:
docker-compose.yml  — Plantilla standalone
# Programar en crontab (cada hora)
0 * * * * /ruta/completa/scripts/cleanup-orphans.sh
Pre-crea /root/.openclaw/workspace  para evitar errores EACCES
Copia un entrypoint personalizado que:
Genera config mínima desde env vars si no hay volumen montado
Reconoce subcomandos (gateway , onboard , devices , dashboard )
Delega al entrypoint original de la imagen base
CMD ["gateway"]  para arranque directo sin shell scripting
Detección automática de arquitectura (amd64  / arm64 )
Extracción de versión desde labels OCI de la imagen base (2026.6.8 )
Tags versionada (openclaw-base:2026.6.8 ) y latest
Build local sin dependencia de registry
# Uso
bash scripts/build-base-image.sh
INF-CAMBIOS-002
3 / 7

Cambio Descripción
image: ghcr.io/openclaw/openclaw:latest  
comentado
Reemplazado por image: 
openclaw-base:latest
command > sh -c "onboard + patch + 
gateway"  comentado (~50 líneas)
Reemplazado por command: 
["gateway"]
Lógica de onboard y patching eliminada La config se monta como 
volumen, el entrypoint maneja el 
caso sin config
src/composer.ts  — Composición de empresas
Cambio Descripción
image: 
ghcr.io/openclaw/openclaw:latest  
comentado
Reemplazado por image: 'openclaw-
base:latest'
command: ["/bin/sh", "-c", "exec 
..."]  comentado
Reemplazado por command: 
['gateway']
healthcheck  agregado Healthcheck con /healthz  para 
waitForHealthy()  (30s intervalo, 60s 
start_period)
src/server.ts  — Timeout de healthcheck
Cambio Descripción
waitForHealthy  timeout: 
120s → 180s
Ajustado para cubrir 60s start_period + 3 retries × 30s 
en healthcheck override
docker-entrypoint.sh  — Bugfix: recursión infinita
Cambio Descripción
exec /usr/local/bin/docker-
entrypoint.sh node openclaw.mjs 
gateway  → exec node openclaw.mjs 
gateway
El entrypoint personalizado sobrescribió 
el original en el mismo path, causando 
recursión infinita. Se corrigió llamando 
node  directamente.
exec /usr/local/bin/docker-
entrypoint.sh node dist/index.js "$@"  
→ exec node dist/index.js "$@"
Idem para subcomandos CLI.
exec /usr/local/bin/docker-
entrypoint.sh "$@"  → exec "$@"
Idem para passthrough.
INF-CAMBIOS-002
4 / 7

scripts/measure-launch.sh  (NUEVO) — Script de medición
Script que realiza N lanzamientos consecutivos vía /api/companies  y extrae métricas por
fase (DNA, config, compose-gen, docker-up, healthcheck). Genera tabla resumen con
promedios, mínimos y máximos.
Resultados de Medición (3 ejecuciones)
Fase Promedio Mínimo Máximo
Total (server) 26.6s 25.1s 27.6s
DNA (workspace) 12ms 8ms 16ms
Config 2.4s 2.1s 2.5s
Compose-gen 2ms 1ms 3ms
Docker up 1.9s 1.7s 2.1s
Healthcheck 22.3s 20.9s 23.0s
Interpretación: El cuello de botella es el healthcheck de Docker (~22s), determinado por el
interval: 30s  del healthcheck override. El tiempo real de arranque del gateway es ~15s
(visible en logs). Una reducción del intervalo a 10s recortaría la espera a ~10s, pero 27s por
instancia ya es aceptable para el perfil de uso.
Conclusión de métricas
La optimización permitió reducir el tiempo de lanzamiento a ~26.6s por instancia. El principal
factor de espera (~22s) corresponde al healthcheck de Docker (intervalo de 30s), no al
proceso interno de OpenClaw (~15s reales de arranque).
2.3 Validación
Se realizaron pruebas de lanzamiento exitoso de instancias con el modelo venice/kimi-
k2-5 :
3. Parámetros de Recursos Aplicados
Creación exitosa de empresa vía POST /api/companies
Generación de subagentes (departamentos)
Se verificó que el agente respondió correctamente a consultas desde la interfaz de chat
utilizando el modelo venice/kimi-k2-5
Contenedor en estado healthy  verificado por healthcheck de Docker
Tiempo total promedio de 26.6s por instancia (3 ejecuciones)
INF-CAMBIOS-002
5 / 7

Perfil cpus memory NODE_OPTIONS pids_limit
Unificado (default) 2.25 cores 1 GB --max-old-space-size=768 300
Fuente: Mediciones documentadas en INF-CONSUMO-003
4. Capacidad del VPS (4 cores · 8 GB RAM)
Perfil Instancias 
máximas
Recomendación 
operativa
Procesamiento local (2.25 cores 
c/u)
1-3 1-2
API externa (0.5 cores c/u) ~6 4-5
Concurrencia combinada 3-4 4
Capacidad teórica estimada basada en límites configurados y mediciones observadas.
5. Archivos Modificados
Archivo Tipo de cambio
docker-compose.yml Modificado
src/server.ts Modificado
src/composer.ts Modificado
frontend/src/app/page.tsx Modificado
.env Modificado
Dockerfile Creado
docker-entrypoint.sh Creado (modificado: bugfix recursión)
scripts/cleanup-orphans.sh Creado
scripts/build-base-image.sh Creado
scripts/measure-launch.sh Creado
6. Notas Técnicas
INF-CAMBIOS-002
6 / 7

7. Conclusiones
Se completó la migración del proveedor de modelos desde OpenAI hacia Venice Kimi K2.5,
manteniendo compatibilidad con la arquitectura existente de OpenClaw.
Asimismo, se implementaron optimizaciones derivadas de INF-CONSUMO-003 e INF-
DOKER-002, reduciendo el consumo de recursos, simplificando el proceso de despliegue y
mejorando la confiabilidad del lanzamiento de instancias Docker.
Las pruebas realizadas confirmaron el correcto funcionamiento de las instancias generadas
y la viabilidad operativa del sistema en un VPS de 4 CPU y 8 GB de RAM.
Todos los cambios de modelo y proveedor se hicieron sin eliminar código: las líneas
anteriores se comentaron y se agregó el nuevo código junto a ellas, con comentarios
identificando el cambio.
Los límites de recursos en los archivos docker-compose.yml  y composer.ts  se
implementaron en formato standalone (mem_limit , cpus , pids_limit ) y no como
deploy.resources.limits , ya que este último solo es funcional en modo Docker
Swarm.
El proxy Node.js (18889→18789) se eliminó por innecesario: el gateway de OpenClaw
escucha en el puerto 18789 y Docker puede mapear el puerto host directamente.
Se creó la imagen derivada openclaw-base  con entrypoint personalizado (Dockerfile
+ docker-entrypoint.sh ). Se construye localmente con scripts/build-base-
image.sh  y no requiere registry: el Dockerfile  viaja con el código y se build ea en
cada máquina (PC/VPS).
El command  de los docker-compose se simplificó de ~50 líneas de shell scripting a
["gateway"] , porque el entrypoint de la imagen personalizada maneja la generación
de config y el arranque del gateway.
INF-CAMBIOS-002
7 / 7