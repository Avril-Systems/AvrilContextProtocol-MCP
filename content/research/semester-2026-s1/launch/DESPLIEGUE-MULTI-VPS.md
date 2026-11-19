# DESPLIEGUE-MULTI-VPS

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/Despliegue-Multi-VPS.pdf`  
**Emitted:** 2026-06  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/specs/lab-master-worker-runtime.md`  
**Staleness:** vps-servers.json schema puede haber evolucionado.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

Despliegue-Multi-VPS
Despliegue Multi-VPS — VPSScheduler
Nota de actualización:
Descripción
Sistema de escalamiento horizontal para agentes OpenClaw. Permite distribuir
contenedores de agentes entre múltiples servidores VPS (locales y remotos) utilizando una
estrategia de First Fit. El sistema maneja automáticamente la instalación de Docker, la
construcción de imágenes, el despliegue vía SSH y el healthcheck en servidores remotos.
Estructura de vps-servers.json
Archivo de configuración ubicado en data/vps-servers.json . Define el pool de servidores
disponibles para despliegue. Se lee en cada request (sin caché), por lo que los cambios
surten efecto inmediatamente sin reiniciar el servidor.
El VPS Scheduler ya no se limita al POST /api/companies : aplica a ambos flujos
(Flujo A /api/companies  y Flujo B /iniciar/:uuid ).
El auto-provisioning ya no se dispara inline en el endpoint con isInProgress() : se
centralizó en src/capacity-guard.ts  (ensureAutoProvision ), compartido por
los dos flujos y gated por demanda activa.
El despliegue remoto se hace mediante tar-over-SSH (tarCopy ), no SCP (el
commit cb31705  reemplazó scp  por tar stream ).
{
  "servers": [
    {
      "id": "string",
      "host": "string",
      "port": number,
      "user": "string",
      "sshKey": "string",
      "maxCompanies": number,
      "label": "string"
    }
  ]
}
Despliegue-Multi-VPS
1 / 8

Campos
Ejemplo completo
id (requerido): Identificador único del servidor. Se usa como clave interna para tracking
de deployments y capacidades. Ejemplo: "worker-1" , "contabo-vps" .
host (requerido): Dirección IP o hostname del servidor. "127.0.0.1"  o "localhost"
se consideran despliegues locales (sin SSH).
port (opcional, default 22): Puerto SSH del servidor.
user (opcional, default "root" ): Usuario SSH para conectarse. Si no es "root" , el
sistema usa sudo  automáticamente en todos los comandos remotos. Requiere que el
usuario tenga NOPASSWD  sudo configurado.
sshKey (opcional): Ruta absoluta o relativa a la clave SSH. Para usuarios locales se
deja vacío "" . Ejemplo: "~/.ssh/id_ed25519" .
maxCompanies (opcional, default 3): Número máximo de contenedores de agentes que
puede alojar este servidor. Equivale al límite de "empresas" concurrentes.
label (opcional, default igual a id ): Nombre legible para humanos. Se usa en logs y
respuestas de la API.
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
      "id": "worker-4",
      "host": "192.168.1.77",
      "port": 22,
      "user": "user",
      "sshKey": "~/.ssh/id_ed25519",
      "maxCompanies": 3,
      "label": "Worker 4"
    },
    {
      "id": "contabo-vps",
      "host": "13.140.138.74",
      "port": 22,
Despliegue-Multi-VPS
2 / 8

Módulos implementados
src/sudo-utils.ts
Módulo utilitario compartido con dos funciones:
src/capacity-service.ts
Clase: SSHCapacityService
Responsable de consultar la capacidad real de cada servidor VPS ejecutando comandos
Docker vía SSH.
Métodos:
Interfaces:
      "user": "root",
      "sshKey": "~/.ssh/id_ed25519",
      "maxCompanies": 3,
      "label": "Contabo VPS"
    }
  ]
}
sudo(user?) : Retorna "sudo "  si el usuario no es root, cadena vacía si es root.
Usado por capacity-service.ts , deployment-executor.ts , vps-provisioner.ts
y server.ts .
execRemote(server, command) : Ejecuta comandos vía SSH en servidores remotos.
Codifica el comando en base64, lo transmite por SSH y lo decodifica/executa en el
servidor destino (echo '...' | base64 -d | bash 2>&1 ). Usa timeout de 120
segundos. Usado por DeploymentExecutor  y la reconciliación en server.ts .
queryAll(servers) : Ejecuta queryOne  en paralelo para todos los servidores.
queryOne(server) : Retorna un objeto VPSCapacity  con running  (contenedores
activos), max  (límite) y available  (disponible). Para servidores locales usa comandos
Docker directos. Para remotos usa SSH con la clave configurada.
getUsedPorts(server) : Retorna los puertos host en uso por contenedores cuyo
nombre empiece con oc- . Se usa para evitar colisiones de puertos al asignar nuevos
deploys.
Despliegue-Multi-VPS
3 / 8

Comportamiento:
src/vps-scheduler.ts
Clase: VPSScheduler
Lógica pura de scheduling sin operaciones de I/O. Implementa estrategia First Fit.
Método principal:
Tipo de retorno:
src/vps-provisioner.ts
Clase: VPSProvisioner
Motor de auto-provisioning para servidores remotos. Garantiza que un VPS tenga Docker,
docker compose, buildx y la imagen openclaw-base:latest  antes de permitir un deploy.
Resultados cacheados en memoria por ID de servidor (se invalidan al reiniciar el proceso).
Cadena de verificación (checkAndPrepare ):
VPSServerConfig : Representa la configuración de un servidor VPS (campos idénticos
a vps-servers.json ).
VPSCapacity : Contiene serverId , running , max  y available .
Los comandos SSH usan timeout de 5 segundos. Si un servidor no responde, se reporta
como capacidad completa (0 disponible) para no asignarle deploys.
Para usuarios no-root, los comandos Docker se ejecutan con sudo .
schedule(servers, capacities) : Recorre la lista de servidores en orden y retorna el
primero con available > 0 . Si ninguno tiene capacidad, retorna { status:
'NO_CAPACITY' } .
{ status: 'READY', server: VPSServerConfig } : Servidor seleccionado para el
deploy.
{ status: 'NO_CAPACITY' } : Todos los servidores están al límite.
1. SSH: Verifica conectividad básica con echo ok .
2. Docker: Si no está instalado, ejecuta installDocker()  que instala desde el repositorio
oficial de Docker (docker-ce, docker-ce-cli, containerd.io, docker-buildx-plugin, docker-
compose-plugin). Si ya existe pero sin buildx, ejecuta ensureDockerRepo()  que agrega
el repo oficial e instala los plugins faltantes.
Despliegue-Multi-VPS
4 / 8

Ejecución remota:
Todos los comandos remotos se codifican en base64, se transmiten por SSH y se
decodifican/executan en el servidor destino. Esto evita problemas de quoting con comillas
anidadas y caracteres especiales. Los comandos incluyen 2>&1  para capturar stderr.
Control de sudo:
El método sudo(server)  usa la función compartida de sudo-utils.ts . Si el usuario del
servidor no es root, todos los comandos de administración (apt-get, systemctl, docker, etc.)
se ejecutan con prefijo sudo .
src/deployment-executor.ts
Clase: DeploymentExecutor
Responsable de transferir y ejecutar el despliegue completo en un servidor remoto vía SSH.
Método deployViaSSH(server, companyBaseDir, projectName, envVars) :
Método cleanupRemote(server, projectName) :
3. Buildx: Si no está instalado, ejecuta installBuildx()  que instala docker-buildx-
plugin  vía apt.
4. Compose: Primero intenta docker-compose  (binario standalone). Si no existe, intenta
docker compose  (plugin). Si el plugin tampoco existe, ejecuta
installComposePlugin()  que instala docker-compose-plugin  vía apt. Luego crea un
wrapper en /usr/local/bin/docker-compose  que delega al plugin y convierte --
version  a version  para compatibilidad.
5. Imagen: Si openclaw-base:latest  no existe, ejecuta buildImage()  que transfiere
los archivos de build (Dockerfile, docker-entrypoint.sh, build-base-image.sh) vía SCP y
ejecuta el script de construcción. Incluye limpieza condicional de system containerd si se
detecta un conflicto (solo elimina el paquete containerd  del sistema sin tocar
/var/lib/docker ).
1. Ejecuta provisioner.checkAndPrepare(server)  para garantizar que el VPS esté listo.
2. Limpia y crea el directorio remoto /tmp/<projectName> .
3. Transfiere el directorio completo de la empresa mediante tar-over-SSH (tarCopy )
(Dockerfile, docker-compose.yml, openclaw.json, workspaces, etc.).
4. Corrige las rutas absolutas de volúmenes en el docker-compose.yml  remoto
(reemplaza rutas locales con rutas relativas).
5. Ejecuta docker compose -f /tmp/<projectName>/docker-compose.yml -p
<projectName> up -d  con las variables de entorno necesarias (PUBLIC_IP ,
OPENCLAW_GATEWAY_TOKEN ).
Despliegue-Multi-VPS
5 / 8

Ejecuta docker compose -p <projectName> down --remove-orphans  y elimina el
directorio temporal remoto.
Ejecución remota:
Usa el mismo patrón de base64 encoding que VPSProvisioner  para evitar problemas de
quoting.
Cambios en archivos existentes
src/deployment-store.ts
src/server.ts
Carga de configuración:
Reservación de puertos:
Agregado campo targetServerId  al registro de deployment para rastrear en qué
servidor se desplegó cada empresa.
Nuevo método countActiveByServer(serverId)  que cuenta deployments con status
pending  o provisioning  para un servidor específico. Se usa para ajustar la
capacidad reportada por SSH y evitar double-counting.
Persistencia a disco: Los registros se guardan automáticamente en
data/deployments.json  con debounce de 1 segundo (máximo 1 escritura/segundo).
Sobreviven reinicios del servidor.
loadFromDisk() : Carga registros desde disco al iniciar. Descarta registros con status
failed  de más de 7 días.
markStale(id, reason) : Cambia status a stale  con una explicación. Se usa durante
la reconciliación para marcar contenedores que desaparecieron después de un reinicio.
getByStatus(status) : Retorna todos los registros con un status dado.
Nuevo status 'stale' : Agregado al union type de DeploymentRecord.status  para
representar contenedores que existían pero ya no están corriendo.
initDeploymentStore() : Función exportada que carga los registros desde disco. Se
llama al arrancar el server.
Nueva función loadVPSServers()  que lee data/vps-servers.json  en cada request.
Valida campos requeridos (id , host ) y aplica defaults (maxCompanies: 3 , port: 22 ,
user: "root" ).
Mapa in-memory reservedPorts  que rastrea puertos asignados a deploys remotos en
vuelo. Esto evita que dos deploys concurrentes al mismo servidor obtengan el mismo
puerto host. Métodos: reservePort() , releasePort() , getReservedPorts() .
Despliegue-Multi-VPS
6 / 8

Scheduling (compartido por los dos flujos):
Despliegue bifurcado en provisionCompany() :
Firewall:
Healthcheck remoto:
URL del agente:
Persistencia y reconciliación:
El PASO 2 reemplazó la verificación de capacidad local (checkVPSCapacity ) por el
VPS Scheduler. Primero consulta capacidades reales vía SSH, ajusta con el conteo in-
memory de deployments pendientes, y ejecuta el scheduling First Fit. Si no hay
capacidad, retorna 503.
Detecta si el servidor destino es remoto (isRemote = host !== '127.0.0.1' && host
!== 'localhost' ).
Para servidores remotos: obtiene puertos usados vía SSH + puertos reservados in-
memory, calcula puerto libre, usa deploymentExecutor.deployViaSSH() , y ejecuta
healthcheck vía SSH (docker inspect  remoto).
Para servidores locales: mantiene el comportamiento original con docker-compose up
y waitForHealthy()  local.
setupInitialConfig()  ahora acepta parámetro skipFirewall . Para deploys
remotos se salta la apertura de puertos UFW (no aplica en servidores externos).
Para servidores remotos, el healthcheck se ejecuta vía SSH polling cada 3 segundos
durante 180 segundos máximo. Usa docker inspect --
format='{{.State.Health.Status}}'  para verificar estado del contenedor.
Para deploys remotos, la URL usa el host  del servidor destino en vez de PUBLIC_IP
del master.
Al iniciar, se ejecuta initDeploymentStore()  que carga los registros de
data/deployments.json  en memoria.
Después de app.listen() , se ejecuta reconcileDeployments() : verifica cada
deployment con status ready  revisando si el contenedor sigue corriendo (local vía
docker inspect , remoto vía SSH). Si un contenedor no existe o no está corriendo, lo
marca como stale .
El cleanup ahora también guarda log entries en el DeploymentStore (addLogEntry() ),
no solo en archivos JSONL.
Despliegue-Multi-VPS
7 / 8

Persistencia de datos
data/deployments.json
Archivo generado automáticamente por DeploymentStore  al persistir. Contiene un array de
objetos DeploymentRecord  serializados. Se escribe con debounce de 1 segundo después
de cada create()  o update() .
Estructura:
[
  {
    "id": "uuid",
    "companyId": "acme_corp",
    "targetServerId": "worker-4",
    "status": "ready",
    "url": "http://192.168.1.77:18890/#token=...",
    "timestamps": {
      "created": 1752600000000,
      "provisioning": 1752600050000,
      "ready": 1752600200000
    },
    "logs": [
      { "phase": "provisioning", "duration": 5000, "level": "INFO", 
"message": "..." }
    ]
  }
]
Si el archivo no existe al iniciar, loadFromDisk()  retorna 0 sin error.
Registros con status failed  de más de 7 días se descartan al cargar.
El archivo está en .gitignore  (incluido en data/ ).
Despliegue-Multi-VPS
8 / 8