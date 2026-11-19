**Status:** HISTORICAL — integración Avril-RAG ↔ Launch (Flujo B)  
**Source:** `archive/semester-2026-s1/integration/INTEGRACION_LAUNCH.md`  
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`  
**Staleness:** Lab producto comercial no llama RAG; doc aplica a Flujo B.

---

# Guía de Integración: Avril-RAG API ↔ Sistema Launch

**Versión del Documento:** 1.0
**Fecha:** Julio 2026
**Destinatario:** Equipo de Desarrollo de Launch (Sistema Cliente)
**Remitente:** Equipo de Backend de Avril-RAG (Sistema Servidor)

---

## 1. Visión General

Este documento detalla los pasos técnicos necesarios para que el sistema **Launch** se conecte de forma segura con la API de **Avril-RAG**. La API está construida con **FastAPI** y utiliza **Autenticación Asimétrica (JWT RS256)** para garantizar que ninguna petición externa no autorizada pueda interactuar con la base de datos.

### Arquitectura de Comunicación

```plain
[ SISTEMA CLIENTE (LAUNCH) ]                       [ SISTEMA SERVIDOR (AVRIL-RAG) ]
             |                                                      |
             |       1. Genera par de llaves (Privada/Pública)----->|
             |                                                      |
             |<---- 2. Recibe 'private_key.pem'                -----|
             |                                                      |
             |--- 3. Firma JWT con 'private_key.pem'                |
             |                                                      |
             |--- 4. Petición HTTP + Header Authorization --------->|
             |                                                      |
             |                                                      |--- 5. Verifica firma con 'public_key.pem' (almacenada en RAG)
             |                                                      |
             |<------ 6. Respuesta JSON (Contrato / Tarjetas) ------|
```

---

## 1.1. Datos de Conexión para Pruebas (Staging)

Para la fase de pruebas y validación de conexión, el equipo de Launch debe utilizar los siguientes parámetros:

- **URL Base de la API:** `http://<IP_DEL_SERVIDOR_STAGING>:8000`
- **Puerto:** `8000`
- **Protocolo:** HTTP (Para staging)
- **Estado del Servidor:** Activo y en espera de validación de IPs.

**Endpoints Rápidos de Prueba:**

- **Público (Sin Token):** `http://<IP_DEL_SERVIDOR_STAGING>:8000/api/blueprints/random`
- **Protegido (Requiere JWT):** `http://<IP_DEL_SERVIDOR_STAGING>:8000/api/blueprints/{uuid}/contrato`

---

## 2. Seguridad: Autenticación RS256 (JWT)

Para acceder a los endpoints internos (gestión de contratos), Launch debe implementar autenticación mediante **JSON Web Tokens (JWT)** firmados criptográficamente con el algoritmo **RS256**.

### 2.1. Distribución de Llaves (Configuración Inicial)

El equipo de **Avril-RAG (Backend)** ya ha generado el par de llaves criptográficas. La distribución es la siguiente:

- **Avril-RAG (Servidor):** Conserva la **Llave Pública (`public_key.pem`)** en el servidor del RAG. Se utiliza exclusivamente para _verificar_ que los tokens fueron firmados por la llave privada correspondiente.
- **Launch (Cliente):** Recibe la **Llave Privada (`private_key.pem`)**. Debe almacenarla de forma segura en sus variables de entorno o gestor de secretos. Se utiliza exclusivamente para _firmar_ los tokens JWT antes de enviar las peticiones.

> **⚠️ Advertencia de Seguridad:** La `private_key.pem` es el "pase de acceso" de Launch. Si se expone o compromete, terceros podrían falsificar peticiones. Launch es responsable de custodiarla. El equipo de Avril-RAG no almacena ni conoce la llave privada.

### 2.2. Construcción del Token JWT

Launch debe generar un JWT antes de cada petición a los endpoints protegidos.

**Estructura del Payload (Claims):**

| Claim | Tipo     | Descripción                                                  | Obligatorio |
| :---- | :------- | :----------------------------------------------------------- | :---------- |
| `sub` | `string` | Identificador del emisor. Ej: `"launch_backend"`             | Sí          |
| `exp` | `int`    | Timestamp de expiración (Unix). **Recomendado: 60 segundos** | Sí          |

**Ejemplo de generación en Python (usando `PyJWT`):**

```python
import jwt
import datetime

# Cargar llave privada desde entorno
with open("private_key.pem", "r") as f:
    private_key = f.read()

# Tiempo de expiración corto (60 segundos recomendados)
tiempo_expiracion = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=60)

payload = {
    "sub": "launch_backend",
    "exp": tiempo_expiracion
}

# Firmar token
token = jwt.encode(payload, private_key, algorithm="RS256")
```

### 2.3. Envío del Token

El token debe ir en la cabecera HTTP `Authorization` con el prefijo `Bearer`:

```http
Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...
```

> **Nota:** Si el token está expirado o la firma es inválida, el servidor retornará `401 Unauthorized`.

---

## 3. Endpoints Disponibles

La API está dividida en dos grupos: **Públicos** (sin autenticación) e **Internos** (requieren JWT).

### 3.1. Endpoints Públicos (Sin Autenticación)

Estos endpoints son para consumo general (ej. mostrar tarjetas en un frontend).

#### `GET /api/blueprints/random`

Retorna 3 ideas de negocio aleatorias (con status `publicada`) formateadas como tarjetas.

**Respuesta Exitosa (200 OK):**

```json
{
  "status": "success",
  "data": [
    {
      "id": "uuid-1234",
      "nombre_empresa": "Acme Agentic",
      "categoria": "SaaS",
      "score": 85,
      "cliente_ideal": "Startups, PYMES",
      "problema": "Automatización de flujos de trabajo manuales",
      "oferta_inicial": "Plataforma de agentes autónomos...",
      "agentes_necesarios": ["Agente Investigador", "Agente Redactor"]
    }
  ]
}
```

#### `GET /api/blueprints/{uuid}/documento_identidad`

Retorna el documento de identidad (Markdown) de una idea específica.

**Parámetros:**

- `uuid` (path): ID de la idea.

**Respuesta Exitosa (200 OK):**

```json
{
  "status": "success",
  "data": {
    "id": "uuid-1234",
    "nombre_empresa": "Acme Agentic",
    "documento_identidad": "# Documento de Identidad\n..."
  }
}
```

---

### 3.2. Endpoints Internos (Requieren Autenticación JWT)

Estos endpoints gestionan la lógica de "compra" y estado de los contratos.

#### `GET /api/blueprints/{uuid}/contrato`

**Reserva** la idea (cambia status a `reservada`) y retorna el contrato completo (JSON plano).

**Parámetros:**

- `uuid` (path): ID de la idea a reservar.

**Respuesta Exitosa (200 OK):**
Retorna el diccionario `params_json` completo de la idea, inyectando un bloque `_pipeline`:

```json
{
  "metadata": { ... },
  "subagentes": [ ... ],
  "orquestador": { ... },
  "limites": { ... },
  "_pipeline": {
    "status_actual": "reservada",
    "documento_identidad": "# Documento..."
  }
}
```

**Posibles Errores:**

- `409 Conflict`: La idea no existe, no está publicada o ya fue reservada.

```json
{
  "status": "error",
  "code": "IDEA_NO_DISPONIBLE",
  "action": "elegir_nueva_idea",
  "detail": "La idea no existe, no está publicada o ya fue reservada."
}
```

#### `PATCH /api/blueprints/{uuid}/status`

Actualiza el estado de una idea (ej. marcar como `adquirida` tras el pago).

**Parámetros:**

- `uuid` (path): ID de la idea.

**Body (JSON):**

```json
{
  "status": "adquirida"
}
```

_Valores permitidos:_ `"borrador"`, `"revisada"`, `"publicada"`, `"adquirida"`, `"reservada"`.

**Respuesta Exitosa (200 OK):**

```json
{
  "status": "success",
  "message": "El estatus de la idea uuid-1234 ha sido actualizado a 'adquirida'"
}
```

---

## 4. Configuración Requerida en Launch

Para que el equipo de Launch pueda conectarse, necesita configurar lo siguiente en su entorno:

### 4.1. Variables de Entorno

| Variable            | Descripción                       | Ejemplo                                 |
| :------------------ | :-------------------------------- | :-------------------------------------- |
| `AVRIL_RAG_API_URL` | URL base del servidor Avril-RAG   | `http://<IP_DEL_SERVIDOR_STAGING>:8000` |
| `PRIVATE_KEY_PATH`  | Ruta al archivo `private_key.pem` | `/secrets/private_key.pem`              |

### 4.2. Dependencias (Python)

Si Launch está escrito en Python, necesita instalar:

```bash
pip install PyJWT cryptography requests
```

### 4.3. Ejemplo Completo de Petición (Python)

```python
import jwt
import datetime
import requests
import os

# Configuración
API_URL = os.getenv("AVRIL_RAG_API_URL", "http://localhost:8000")
PRIVATE_KEY_PATH = os.getenv("PRIVATE_KEY_PATH", "private_key.pem")

# 1. Generar Token JWT
def get_token():
    with open(PRIVATE_KEY_PATH, "r") as f:
        private_key = f.read()

    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=60)
    payload = {"sub": "launch_backend", "exp": exp}
    return jwt.encode(payload, private_key, algorithm="RS256")

# 2. Reservar un contrato
def reservar_contrato(uuid_idea):
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get(
        f"{API_URL}/api/blueprints/{uuid_idea}/contrato",
        headers=headers
    )

    if response.status_code == 200:
        print("Contrato reservado:", response.json())
    elif response.status_code == 409:
        print("Idea no disponible, elige otra.")
    else:
        print("Error:", response.status_code, response.text)

# 3. Marcar como adquirida (después del pago)
def marcar_adquirida(uuid_idea):
    token = get_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {"status": "adquirida"}

    response = requests.patch(
        f"{API_URL}/api/blueprints/{uuid_idea}/status",
        headers=headers,
        json=payload
    )

    print("Status actualizado:", response.json())

# --- Uso ---
# reservar_contrato("uuid-1234")
# marcar_adquirida("uuid-1234")
```

---

## 5. Validaciones Adicionales del Servidor

Además de la firma JWT, el servidor Avril-RAG aplica dos capas extra de seguridad. Launch debe proporcionar la información necesaria para que estas validaciones funcionen correctamente.

### 5.1. Validación del Emisor (`sub`)

El servidor verifica que el claim `sub` del JWT coincida con un valor pre-configurado. Esto evita que un token firmado por otra entidad (incluso con la misma llave privada) sea aceptado.

**Qué debe hacer Launch:**

- Informar al equipo de Avril-RAG el valor exacto que usará en el claim `sub` de sus tokens (ej. `"launch_backend"`).
- Usar **siempre el mismo valor** en todas las peticiones.

**Ejemplo de payload correcto:**

```json
{
  "sub": "launch_backend",
  "exp": 1751234567
}
```

**Error si el `sub` no coincide:**

```json
{
  "detail": "Emisor no autorizado. Se esperaba 'launch_backend'."
}
```

> Código HTTP: `401 Unauthorized`

### 5.2. Filtro de IPs (Whitelist)

El servidor solo acepta peticiones a los endpoints internos (`/contrato`, `/status`) desde direcciones IP previamente autorizadas. Las rutas públicas (`/random`, `/documento_identidad`) no están sujetas a este filtro.

**Qué debe hacer Launch:**

- Proporcionar al equipo de Avril-RAG la **lista de IPs públicas** desde donde se originarán las peticiones.
- Si Launch usa múltiples servidores o balanceadores de carga, debe incluir todas las IPs de salida.
- Si Launch cambia de infraestructura, debe notificar las nuevas IPs con anticipación.

**Formato esperado para enviar las IPs:**

```
IPs de Launch para whitelist:
- 203.0.113.42   (Servidor principal)
- 198.51.100.10  (Servidor de respaldo)
- 192.0.2.5      (Proxy de salida)
```

**Error si la IP no está en la whitelist:**

```json
{
  "detail": "Acceso denegado. IP 203.0.113.99 no está en la whitelist."
}
```

> Código HTTP: `403 Forbidden`

### 5.3. Resumen de Validaciones por Endpoint

| Endpoint                                         | JWT (RS256) | Validación `sub` | IP Whitelist |
| :----------------------------------------------- | :---------: | :--------------: | :----------: |
| `GET /api/blueprints/random`                     |             |                  |              |
| `GET /api/blueprints/{uuid}/documento_identidad` |             |                  |              |
| `GET /api/blueprints/{uuid}/contrato`            |             |                  |              |
| `PATCH /api/blueprints/{uuid}/status`            |             |                  |              |

---
