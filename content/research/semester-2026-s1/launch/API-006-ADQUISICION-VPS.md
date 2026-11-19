# API-006-ADQUISICION-VPS

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/API-006-ADQUISICION-VPS.pdf`  
**Emitted:** 2026-06  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/guides/contabo-autobuy-production.md`  
**Staleness:** Auto-provision centralizado en capacity-guard; validar contra LaunchOpenClaw actual.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

API-006-ADQUISICION-VPS
API-006-ADQUISICION-VPS: Despliegue Multi-VPS y
Auto-Provisioning Contabo
Nota de actualización:
Flujo de Despliegue de Empresas
Cuando se recibe una petición para crear una empresa nueva (POST /api/companies ), el
sistema ejecuta el siguiente proceso completo:
El disparo de auto-provisioning ya no ocurre inline en POST /api/companies  con
isInProgress() . Se centralizó en src/capacity-guard.ts
(ensureAutoProvision ), compartido por ambos flujos (A y B) y además ejecutado
por un guardian periódico/startup solo si hay demanda activa
(deployments.countActive() > 0 ).
El despliegue remoto de empresas usa tar-over-SSH (tarCopy ), no SCP (el commit
cb31705  reemplazó scp  por tar stream ). La transferencia de archivos de build
de la imagen (buildImage  en vps-provisioner.ts ) sí conserva scpRemote .
1. Se recibe la petición con los datos de la empresa y se valida el request.
2. Se cargan los servidores disponibles desde data/vps-servers.json . Siempre se
agrega master-local  como opción de respaldo, incluso si no está en el archivo de
configuración.
3. Se consulta la capacidad real de cada servidor ejecutando comandos Docker vía SSH
para contar cuántos contenedores oc-*  están corriendo.
4. Se ajustan las capacidades cruzando el conteo de Docker con los deployments
pendientes registrados en memoria, para evitar conteo duplicado cuando un deploy está
en curso pero el contenedor aún no aparece en Docker.
5. Si la capacidad total de todos los servidores cae a 1 o menos slots disponibles y no hay
un provisioning de VPS en curso, se dispara en background la creación automática de
un nuevo VPS en Contabo vía API. Esto es asíncrono y no bloquea la creación de la
empresa actual.
6. El scheduler First Fit recorre la lista de servidores en orden y selecciona el primero que
tenga al menos 1 slot disponible.
7. Si ningún servidor tiene capacidad, se retorna error 503 indicando que todos los
servidores están al límite.
8. Se crea un registro de deployment en data/deployments.json  con status pending ,
vinculado al servidor seleccionado.
API-006-ADQUISICION-VPS
1 / 13

Además, al iniciar el servidor se ejecuta una reconciliación que verifica si los deployments
con status ready  siguen corriendo. Si un contenedor desapareció (por reinicio, crash, etc.),
se marca como stale . Esta reconciliación se repite automáticamente cada 5 minutos.
1. Descripción General
Sistema de escalamiento horizontal para agentes OpenClaw. Distribuye contenedores de
agentes entre múltiples servidores VPS utilizando una estrategia de First Fit. Incluye auto-
provisioning automático: cuando la capacidad disponible cae a 1 slot, el sistema crea un
nuevo VPS en Contabo vía API, lo provisiona con Docker/Compose/imagen base, y lo
incorpora al pool — todo sin intervención manual.
Componentes principales
Componente Archivo Función
ContaboClient src/contabo-
client.ts
Cliente API Contabo (OAuth2, 
secrets, instancias)
ContaboAutoProvisioner src/contabo-
provisioner.ts
Orquestador de provisioning 
automático
SSHCapacityService src/capacity-
service.ts
Consulta capacidad real vía SSH
VPSScheduler src/vps-
scheduler.ts
Lógica de scheduling First Fit
VPSProvisioner src/vps-
provisioner.ts
Auto-provisioning en VPS 
remotos (Docker, compose, 
imagen)
9. Se responde inmediatamente al cliente con el deploymentId  y status pending  (código
HTTP 202), sin esperar a que termine el despliegue.
10. En background, se ejecuta el provisioning completo. Si el servidor destino es local
(127.0.0.1 o localhost), se ejecuta docker-compose up  directamente. Si es remoto, se
transfiere el directorio completo de la empresa mediante tar-over-SSH (tarCopy ), se
ajustan las rutas absolutas de volúmenes en el docker-compose.yml  remoto, y se
ejecuta docker compose up  con las variables de entorno necesarias.
11. Se realiza healthcheck esperando que el contenedor alcance estado healthy. En
servidores locales se usa waitForHealthy()  con polling local. En servidores remotos
se ejecuta docker inspect  vía SSH cada 3 segundos durante un máximo de 180
segundos.
12. Si el healthcheck es exitoso, el status del deployment cambia a ready  y se almacena la
URL del agente. Si falla, el status cambia a failed  y se registra el error.
API-006-ADQUISICION-VPS
2 / 13

Componente Archivo Función
DeploymentExecutor src/deployment-
executor.ts
Transferencia y despliegue vía 
SSH
sudo-utils src/sudo-utils.ts Utilidades SSH/SCP 
centralizadas con fallback
2. Archivos Nuevos
src/contabo-client.ts  (311 líneas)
Cliente completo para la API de Contabo.
Funcionalidades:
const AUTH_URL = 
'https://auth.contabo.com/auth/realms/contabo/protocol/openid-
connect/token';
const API_BASE = 'https://api.contabo.com';
interface ContaboCredentials {
  clientId: string;
  clientSecret: string;
  apiUser: string;
  apiPassword: string;
}
interface TokenData {
  accessToken: string;
  expiresAt: number;
}
getToken() : Autenticación OAuth2 con caché de tokens (renovación 60s antes de
expirar)
createSecret() : Crear secrets SSH/password (con caché en disco)
createInstance() : Crear instancias VPS
getInstance() : Obtener estado de instancia
listInstances() : Listar todas las instancias
testConnection() : Verificar conexión completa (auth + instances + secrets)
expandHome() : Expandir ~  a ruta absoluta
API-006-ADQUISICION-VPS
3 / 13

Caché de Secrets:
src/contabo-provisioner.ts  (291 líneas)
Orquestador de provisioning automático.
Flujo de 8 pasos:
Constantes:
Tiempos de espera: Hay dos fases con timeouts separados. El polling de la instancia (Step
5) usa 60 intentos cada 10 segundos, para un máximo de 10 minutos esperando que
Contabo reporte status "running". Una vez con la IP, el provisioning vía SSH (Step 6:
Docker, compose, imagen base) tiene su propio timeout de 30 minutos con reintentos cada
15 segundos, incluyendo una espera inicial de 30 segundos para que el daemon SSH
arranque. El tiempo total peor caso es de aproximadamente 40 minutos.
3. Archivos Modificados
src/sudo-utils.ts  (140 líneas, +100 líneas)
Centralización de ejecución SSH/SCP con fallback automático por contraseña.
// Persiste en data/contabo-secrets.json
private secretIdCache: Map<string, number> = new Map();
private cacheFile: string;
1. Pre-flight check (credenciales, auth, SSH key, root password)
2. Generar/verificar SSH key localmente
3. Subir SSH key a Contabo (secrets API)
4. Subir root password si está configurado
5. Crear instancia VPS vía API
6. Poll hasta que esté "running" y obtener IP
7. Provisionar via SSH (Docker, compose, imagen openclaw-base)
8. Registrar en data/vps-servers.json
const MAX_POLL_ATTEMPTS = 60;
const POLL_INTERVAL_MS = 10000; // 10 segundos
const TERMINAL_STATUSES = ['error', 'uninstalled', 
'product_not_available',
                           'verification_required', 'pending_payment'];
API-006-ADQUISICION-VPS
4 / 13

Funciones exportadas:
Lógica de fallback:
Instalación automática de sshpass:
src/capacity-service.ts
Refactorizado para usar utilidades centralizadas.
Cambios:
export async function execRemote(
  server: VPSServerConfig,
  command: string
): Promise<string>
export async function scpRemote(
  server: VPSServerConfig,
  localPath: string,
  remotePath: string,
  recursive: boolean = true
): Promise<void>
1. Si es localhost → ejecución directa (sin SSH)
2. Si tiene SSH key → intentar con key
3. Si falla key y tiene password → instalar sshpass y usar password
4. Si no hay key ni password → error
async function ensureSshpass(): Promise<void> {
  // Detecta OS (RHEL/Debian)
  // Intenta: dnf → apt-get → fallback → yum
  // Instala sshpass automáticamente
}
Eliminación de lógica SSH duplicada
Uso de execRemote()  de sudo-utils
Campo password  agregado a VPSServerConfig
// Antes (duplicado)
const keyOpt = server.sshKey ? `-i ${server.sshKey}` : '';
const portOpt = `-p ${server.port}`;
const user = server.user || 'root';
API-006-ADQUISICION-VPS
5 / 13

src/deployment-executor.ts
Refactorizado para usar utilidades centralizadas.
Cambios:
src/vps-provisioner.ts
Motor de auto-provisioning para servidores remotos.
Cadena de verificación (checkAndPrepare ):
const s = sudo(user);
const { stdout } = await execPromise(
  `ssh -o ConnectTimeout=${SSH_CONNECT_TIMEOUT} ...`,
  { timeout: SSH_CONNECT_TIMEOUT * 1000 }
);
// Después (centralizado)
const output = await execRemote(server,
  `docker ps --filter "name=oc-" --format "{{.Ports}}" | grep -oP '\\d+(?
=->18789)'`
);
Eliminación de execRemote()  privada duplicada
Uso de execRemote()  y scpRemote()  de sudo-utils
// Antes
await this.execRemote(server, `rm -rf ${remoteDir} && mkdir -p 
${remoteDir}`);
await execPromise(
  `scp -o ConnectTimeout=10 -o StrictHostKeyChecking=no -r ${keyOpt} 
${portOpt} ...`
);
// Después
await execRemote(server, `rm -rf ${remoteDir} && mkdir -p ${remoteDir}`);
await scpRemote(server, `${companyBaseDir}/.`, `${remoteDir}/`, true);
1. SSH: Verifica conectividad básica con echo ok .
2. Docker: Si no está instalado, ejecuta installDocker()  que instala desde el repositorio
oficial de Docker.
3. Buildx: Si no está instalado, ejecuta installBuildx() .
API-006-ADQUISICION-VPS
6 / 13

Cambios recientes:
4. Cambios en src/server.ts
Import e instanciación
Carga de configuración
Scheduling (provoca el auto-provisioning)
Actualizado: este disparo inline se movió a src/capacity-guard.ts  →
ensureAutoProvision() , invocado por ambos flujos y por un guardian
periódico/startup solo si hay demanda activa (deployments.countActive() > 0 ). El
fragmento siguiente es la versión histórica (inline en registrar):
4. Compose: Primero intenta docker-compose  (binario standalone). Si no existe, intenta
docker compose  (plugin). Crea wrapper en /usr/local/bin/docker-compose  que
delega al plugin.
5. Imagen: Si openclaw-base:latest  no existe, ejecuta buildImage()  que transfiere
archivos vía SCP y ejecuta script de construcción.
Eliminación de execRemote()  privada duplicada
Corrección del wrapper de docker-compose (escapado de caracteres via base64)
// Wrapper corregido via base64
const wrapper = `#!/bin/bash
args=("$@")
for i in "\${!args[@]}"; do
  if [[ "\${args[\$i]}" == "--version" ]]; then
    args[\$i]="version"
  fi
done
exec docker compose "\${args[@]}"`;
const b64 = Buffer.from(wrapper).toString('base64');
await execRemote(server, `echo "${b64}" | base64 -d | ...`);
import { ContaboAutoProvisioner } from './contabo-provisioner';
const autoProvisioner = new ContaboAutoProvisioner();
Función loadVPSServers()  lee data/vps-servers.json  en cada request (sin caché).
Siempre incluye master-local  como opción de respaldo.
API-006-ADQUISICION-VPS
7 / 13

Despliegue bifurcado
Endpoint nuevo
Reconciliación periódica
5. Persistencia de Datos
data/vps-servers.json
// Auto-provision trigger: si solo queda 1 slot total, crear nuevo VPS
const totalAvailable = capacities.reduce((sum, c) => sum + c.available, 
0);
if (totalAvailable <= 1 && !autoProvisioner.isInProgress()) {
    console.log(`[ContaboAuto] Low capacity: ${totalAvailable} slot(s) 
remaining`);
    autoProvisioner.checkAndTrigger(servers).catch(err => {
        console.error(`[ContaboAuto] Background auto-provision error: 
${err.message}`);
    });
}
Detecta si el servidor destino es remoto (isRemote = host !== '127.0.0.1' && host
!== 'localhost' ).
Servidores remotos: obtiene puertos usados vía SSH + puertos reservados in-memory,
calcula puerto libre, usa deploymentExecutor.deployViaSSH() , healthcheck vía SSH.
Servidores locales: mantiene el comportamiento original con docker-compose up  y
waitForHealthy()  local.
app.get('/api/contabo/status', async (_req, res) => {
    const status = await autoProvisioner.preflightCheck();
    return res.status(status.ok ? 200 : 400).json({
        success: status.ok,
        ...status.steps,
    });
});
// Reconciliación cada 5 minutos
setInterval(() => reconcileDeployments(), 5 * 60 * 1000);
API-006-ADQUISICION-VPS
8 / 13

Archivo de configuración del pool de servidores. Se lee en cada request (sin caché).
data/deployments.json
Registro generado automáticamente por la clase DeploymentStore . Se crea en disco la
primera vez que se registra un deployment y se actualiza con debounce de 1 segundo tras
cada create()  o update() . Los registros con status failed  de más de 7 días se
descartan al cargar.
data/contabo-secrets.json
Archivo generado dinámicamente por ContaboClient  la primera vez que se crea un secret
vía la API de Contabo. Almacena el mapeo nombre → secretId para evitar crear duplicados.
No preexiste: se crea bajo demanda cuando se ejecuta createSecret() . No commitear.
6. Configuración del .env
Variables Contabo API (requeridas)
Variable Descripción
CONTABO_CLIENT_ID Client ID de Contabo API
CONTABO_CLIENT_SECRET Client Secret de Contabo API
CONTABO_API_USER Usuario API de Contabo (email)
CONTABO_API_PASSWORD Contraseña API de Contabo
{
  "servers": [
    {
      "id": "string",
      "host": "string",
      "port": number,
      "user": "string",
      "sshKey": "string",
      "password": "string",
      "maxCompanies": number,
      "label": "string"
    }
  ]
}
API-006-ADQUISICION-VPS
9 / 13

Variables Auto-Provisioning (opcionales)
Variable Default Descripción
DRY_RUN false Modo simulación
CONTABO_SSH_KEY_PATH ~/.ssh/id_ed25519 Ruta SSH key
CONTABO_VPS_ROOT_PASSWORD (sin) Contraseña root para nuevos 
VPS
CONTABO_VPS_PRODUCT_ID V91 VPS 10 NVMe (75GB)
CONTABO_VPS_REGION EU Región
CONTABO_VPS_PERIOD 1 Meses de contrato
Variables del Servidor
Variable Descripción
PUBLIC_IP IP pública del servidor master
Ejemplo completo
Product IDs de Contabo
# Contabo API
CONTABO_CLIENT_ID=a1b2c3d4-e5f6-7890-abcd-ef1234567890
CONTABO_CLIENT_SECRET=ABCDEFGH1234567890abcdef
CONTABO_API_USER=tu@email.com
CONTABO_API_PASSWORD=TuPasswordSegura123!
# Auto-provisioning
DRY_RUN=true
CONTABO_SSH_KEY_PATH=~/.ssh/id_ed25519
CONTABO_VPS_ROOT_PASSWORD=TuPasswordRootSegura
CONTABO_VPS_PRODUCT_ID=V91
CONTABO_VPS_REGION=EU
CONTABO_VPS_PERIOD=1
# Servidor principal
PUBLIC_IP=203.0.113.10
API-006-ADQUISICION-VPS
10 / 13

Product ID Producto Disco
V91 VPS 10 NVMe 75 GB
V92 VPS 10 SSD 150 GB
V94 VPS 20 NVMe 100 GB
V97 VPS 30 NVMe 200 GB
Regiones disponibles
EU , US-central , US-east , US-west , SIN , UK , AUS , JPN , IND
7. Modo Dry-Run
Cuando DRY_RUN=true , el sistema simula todo el proceso sin crear VPS reales.
Comportamiento:
Para activar:
Ejemplo de salida:
ContaboClient : Retorna tokens e IDs fake
ContaboAutoProvisioner : Simula provisioning completo
execRemote() : Se ejecuta normalmente en localhost
createInstance() : Retorna { instanceId: 99901, status: 'running' }
export DRY_RUN=true
npm run dev
[DRY_RUN] === STARTING DRY RUN PROVISIONING ===
[DRY_RUN] Step 1: SSH key ready
[DRY_RUN] Step 2: SSH key uploaded (secretId=99901)
[DRY_RUN] Step 3: No root password configured
[DRY_RUN] Step 4: Creating VPS (product=V91, region=EU, period=1mo)...
[DRY_RUN] Step 4: VPS created (instanceId=99900, status=running)
[DRY_RUN] Step 5: Fake IP 10.0.0.99 not reachable, using existing VPS for 
test
[DRY_RUN] Step 6: Provisioning VPS via SSH (Docker, compose, image)...
[DRY_RUN] Step 6: VPS provisioned (Docker, compose, image ready)
API-006-ADQUISICION-VPS
11 / 13

8. Flujo de Auto-Provisioning
9. Notas Importantes
Seguridad
Costos
Fallback
[DRY_RUN] Step 7: Would register contabo-auto-99900 (10.0.0.99) — skipping
[DRY_RUN] === DRY RUN COMPLETE ===
1. Se crea una empresa (POST /api/companies ).
2. Se cargan servidores desde data/vps-servers.json  (siempre incluye master-local).
3. Se consulta capacidad real de cada servidor vía SSH.
4. Si la capacidad total ≤ 1 slot y no hay provisioning en curso → dispara auto-provisioning
en background.
5. ContaboAutoProvisioner  ejecuta:
Pre-flight check → autenticación
Generar/verificar SSH key
Subir SSH key + root password a Contabo
Crear instancia VPS vía API
Poll cada 10s hasta "running" (máx 10 min)
Provisionar vía SSH con retry cada 15s (máx 30 min): Docker, compose, imagen
openclaw-base
Registrar en data/vps-servers.json
Credenciales de Contabo en variables de entorno, nunca hardcodeadas
Secrets generados bajo demanda en data/contabo-secrets.json  (no commitear)
El modo dry-run no toca credenciales reales
testConnection()  y preflightCheck()  usan solo endpoints GET (gratuitos)
createInstance()  y createSecret()  generan costos en la cuenta de Contabo
El auto-provisioning se dispara solo cuando queda 1 slot de capacidad
Siempre se incluye master-local como opción de despliegue
Si vps-servers.json  no existe, se crea automáticamente
API-006-ADQUISICION-VPS
12 / 13

Fallback automático de autenticación: SSH key → contraseña (via sshpass)
API-006-ADQUISICION-VPS
13 / 13