**Status:** HISTORICAL — INF-RAG-001 corpus negocio
**Source:** `archive/semester-2026-s1/integration/Documentacion.md`
**Lab SoT:** `docs/specs/launcher-flujo-a-b.md`
**Staleness:** Markdown hermano de Documentacion.pdf; puede solapar.

---

**Versión:** 2.3.0
**Stack:** Python 3.12+ · Scrapy 2.11 · LLM modular (NVIDIA/OpenAI/Gemini/Groq) · Embeddings modular (nv-embedqa-e5-v5 / text-embedding-3) · Supabase + pgvector

---

## TABLA DE CONTENIDOS

1. [Visión General](#visión-general)
2. [Arquitectura de Alto Nivel](#arquitectura-de-alto-nivel)
3. [Estructura de Archivos](#estructura-de-archivos)
4. [Pipeline de Datos](#pipeline-de-datos)
5. [Arquitectura de Spiders](#arquitectura-de-spiders)
6. [Arquitectura de Datos](#arquitectura-de-datos)
7. [Modelo de Base de Datos](#modelo-de-base-de-datos)
8. [Mapa de Dependencias](#mapa-de-dependencias)
9. [Arquitectura LLM/Embeddings Modular](#arquitectura-llmembeddings-modular)
10. [Servicios Externos](#servicios-externos)
11. [Arquitectura de Despliegue](#arquitectura-de-despliegue)
12. [Flujo de Señales y Errores](#flujo-de-señales-y-errores)
13. [Estado de Implementación](#estado-de-implementación)

---

## VISIÓN GENERAL

Avril-RAG es un **pipeline RAG autónomo** que procesa noticias sobre negocios agénticos a través de 6 etapas secuenciales, con scraping paralelo y proveedores LLM/embeddings intercambiables:

### Flujo de principio a fin

```plain
① 27+ Fuentes Web (scraping paralelo v2.3)
    │
    ├──► Scrapy hackernews ──┐
    ├──► Scrapy techcrunch ──┤  ThreadPoolExecutor (3.3x más rápido)
    ├──► Scrapy producthunt ─┤
    └──► Scrapy generic ─────┘  Secuencial sin timeout
                         │
                         ▼
                  noticias.json
                         │
                         ▼
             ② Evaluador LLM (filtro VC)
                  │ solo las viables
                  ▼
             ③ Destilador LLM (JSON estructurado)
                  │
                  ▼
             ④ Validador Pydantic (contrato estricto)
                  │ contrato OK
                  ▼
             ⑤ Generador Embeddings (NVIDIA/OpenAI, 1024/1536/3072d)
                  │
                  ▼
             ⑥ Supabase + pgvector (Persistencia + Pipeline RAG Identidad)
```

---

## ARQUITECTURA DE ALTO NIVEL

### Sistema de Módulos — 5 capas

El proyecto se organiza en 5 capas con responsabilidades claramente delimitadas:

#### Capa 1 — Orquestador (`main.py`)

- `main.py` — Pipeline completo, 4 fases secuenciales con scraping paralelo (v2.3)
  - Controla el flujo Fase 1 → Fase 2 → Fase 3 → Fase 4
  - Coordina los 4 spiders usando `ThreadPoolExecutor` (hackernews, techcrunch, producthunt en paralelo; generic secuencial sin timeout)
  - Maneja argumentos CLI ( `--limite`, `--fuente`, etc.)

#### Capa 2 — Ingesta (`src/ingestion/`)

- `src/ingestion/scrapers/rag_scraper/spiders/hackernews_spider.py` — API Algolia Search (3 queries con keywords)
- `src/ingestion/scrapers/rag_scraper/spiders/techcrunch_spider.py` — RSS Feed de TechCrunch AI
- `src/ingestion/scrapers/rag_scraper/spiders/producthunt_spider.py` — API GraphQL de Product Hunt (20 posts/día)
- `src/ingestion/scrapers/rag_scraper/spiders/generic_spider.py` — Link Discovery automático sobre 24 URLs
- `src/ingestion/scrapers/rag_scraper/items.py` — Definición del Item `NoticiaItem` (titulo, resumen, url, fecha, fuente, hash_url)
- `src/ingestion/scrapers/rag_scraper/pipelines.py` — `DedupPipeline` (deduplicación en memoria por `hash_url`)
- `src/ingestion/scrapers/rag_scraper/settings.py` — Rate limiting, headers, token ProductHunt

> **Flujo de datos:** Orquestador → (ThreadPoolExecutor) → Spiders en paralelo → consolidación → `noticias.json` → Capa 3

#### Capa 3 — Procesamiento y LLM (`src/llm/` & `src/prompts/`)

- `src/llm/nvidia_client.py` — **Modular v2.3**: Configuración centralizada del LLM (Soporta NVIDIA, OpenAI, Gemini, Groq)
- `evaluar_relevancia()` — Paso 1: Filtro VC binario (¿es un negocio agéntico viable?)
- `destilar()` — Paso 2: LLM transforma noticia → JSON estructurado (schema v1.1.0), usa `LLMConfig` para el cliente
- `validar()` — Paso 3: Validación estricta con Pydantic ( `ContratoEmpresaAgentica`)
- `generar_documento_identidad()` — Paso 4: Markdown narrativo (squads + topology)

> **Flujo de datos:** `noticias.json` → Evaluación → Destilación → Validación → Identidad → `ideas_borrador.json` → Capa 4

#### Capa 4 — Vectorización y Persistencia (`src/vectordb/` & `src/embeddings/`)

- `src/embeddings/nvidia_embedder.py` — **Modular v2.3**: Configuración centralizada de embeddings (NVIDIA, OpenAI, Custom)
- `src/vectordb/client.py` — `insertar_idea()` con INSERT directo PostgreSQL + embedding vía `EmbeddingsConfig`
- `src/vectordb/setup.py` — DDL: crea tabla `ideas_negocio`, extensión `vector`, índices HNSW
- `src/utils/monitoreo_bd.py` — Dashboard JSON de salud de la BD vectorial

#### Capa 5 — API y Servidor (`src/api/`)

- `src/api/server.py` — **NUEVO v2.3**: Servidor FastAPI que expone los datos del pipeline a aplicaciones frontend.
  - **Framework**: FastAPI + Uvicorn (ASGI).
  - **Cliente**: Usa el SDK de Supabase (`supabase-py`) para consultar la tabla `ideas_negocio`.
  - **CORS**: Configurado para permitir peticiones desde dominios externos (ej. Vercel).
  - **Endpoint principal**: `GET /api/blueprints/random` — Retorna 3 ideas de negocio aleatorias formateadas como tarjetas (`BlueprintCard`), extrayendo datos anidados de `params_json` (metadata, subagentes).

#### Capa 6 — Contratos (`src/contracts/`)

- `src/contracts/models.py` — Schema `INF-RAG-000 v1.1.0`, todos los Pydantic `BaseModel`
  - Es usado tanto por la Capa 3 (validación) como por la Capa 4 (estructura de inserción)

---

### Ciclo de ejecución semanal

```plain
┌─────────────────────────────────────────────────────────────────┐
│  systemd timer: Viernes 12:00 PM UTC (Persistent=true)          │
│                                                                 │
│   FASE 1      ──►   FASE 2   ──►   FASE 3     ──►  FASE 4       │
│  Scraping           Evaluación     Destilación     Persistencia │
│  Paralelo           Filtro VC      LLM → JSON      Supabase     │
│                                                                 │
│  ▼ noticias.json        ▼ solo viables     ▼ validados          │
│                                                       │         │
│  ◄────────── siguiente viernes ───────────────────────┘         │
└─────────────────────────────────────────────────────────────────┘
```

---

## ESTRUCTURA DE ARCHIVOS

```plain
rag_avril/
├── data/                       # Estado y cachés
│   ├── ideas_borrador.json     # Registro DEDUP y respaldo
│   ├── noticias.json           # Salida cruda de scrapers
│   └── urls_fuentes.json       # Banco de URLs para spider generic
├── deploy/                     # Configuración de servidor
│   ├── avril-rag.service       # Unit de systemd
│   └── avril-rag.timer         # Timer de systemd
├── documentos_identidad/       # Output: Documentos Markdown narrativos
├── src/                        #  Lógica Modular
│   ├── api/                    # Servidor API
│   │   └── server.py           # Endpoints FastAPI
│   ├── contracts/              # Modelos Pydantic (Contratos)
│   │   └── models.py           # Schema INF-RAG-000 v1.1.0
│   ├── embeddings/             # Configuración de vectores
│   │   └── nvidia_embedder.py  # EmbeddingsConfig (Multi-proveedor)
│   ├── ingestion/              # Framework de Scraping
│   │   └── scrapers/
│   │       └── rag_scraper/
│   │           ├── scrapy.cfg
│   │           ├── items.py
│   │           ├── pipelines.py
│   │           ├── settings.py
│   │           └── spiders/    # Spiders (generic, hn, ph, tc)
│   ├── llm/                    # Integración LLM
│   │   ├── nvidia_client.py    # LLMConfig (Multi-proveedor)
│   │   └── distilador.py       # Lógica de evaluación y destilación
│   ├── prompts/                # Plantillas de prompts
│   │   ├── destilacion.py
│   │   ├── evaluacion.py
│   │   └── identidad.py
│   ├── retrieval/              # Consultas RAG
│   │   └── retriever.py
│   ├── utils/                  # Herramientas transversales
│   │   ├── activar_vault.py
│   │   └── monitoreo_bd.py
│   └── vectordb/               # Interfaz de Base de Datos
│       ├── client.py           # Inserción y Pipeline RAG
│       └── setup.py            # DDL y configuración inicial
├── tests/                      # Pruebas
│   ├── test_carga_final.py
│   └── test_config.py
├── main.py                     # Entrypoint del Pipeline
├── requirements.txt            # Dependencias
└── avril-rag.log               # Log unificado
```

---

## PIPELINE DE DATOS

### Flujo Completo — 4 Fases

#### Disparador

El pipeline se activa automáticamente por el **systemd timer** cada viernes a las 12:00 PM UTC.

---

#### FASE 1 — Scraping Paralelo (v2.3)

**Qué hace:** Ejecuta los 4 spiders Scrapy. Los 3 spiders de API rápida se ejecutan en paralelo; el spider genérico se ejecuta secuencialmente sin timeout.

**Flujo de ejecución híbrida:**

```plain
┌──────────────────────────────────────────────────────────┐
│  ThreadPoolExecutor (max_workers=3)                      │
│                                                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌─────────┐ │
│  │ hackernews       │  │ techcrunch       │  │product  │ │
│  │ (Algolia API)    │  │ (RSS Feed)       │  │hunt     │ │
│  │ ~40s             │  │ ~45s             │  │ ~35s    │ │
│  └──────────────────┘  └──────────────────┘  └─────────┘ │
│                                                          │
│  Tiempo total = max(40, 45, 35) = 45s (no 120s)          │
└──────────────────────────────────────────────────────────┘

   ┌────────────────────────────────────────────────────┐
   │ generic (secuencial, sin timeout)                  │
   │ Link Discovery sobre 24 URLs                       │
   │ Sin límite de tiempo — puede tomar 300s+           │
   └────────────────────────────────────────────────────┘
```

**Beneficio:** Hasta **3.3x más rápido** que la ejecución secuencial anterior (150s → 45s para spiders API).

**Procedimiento:**

1. Detecta todos los spiders en `src/ingestion/scrapers/rag_scraper/spiders/`
2. Separa `generic` del resto de spiders
3. Ejecuta los spiders API en paralelo con `ThreadPoolExecutor` (timeout 120s c/u)
4. Ejecuta `generic` secuencialmente sin timeout
5. Consolida todos los resultados en un solo array
6. Guarda `noticias.json` como respaldo histórico

**Salida:** `noticias.json` — array de objetos `NoticiaItem` (titulo, resumen, url, fecha, fuente, hash_url)

---

#### FASE 2 — Evaluación VC

**Qué hace:** Filtra las noticias para quedarse solo con las que describen negocios agénticos viables.

**Sub-pasos:**

1. `tiene_contenido_util()` — Filtro rápido: descarta noticias cuyo resumen es igual al título o tiene menos de 20 caracteres extra (sin log, descarte silencioso)
2. `evaluar_relevancia()` — LLM (modelo según `LLMConfig`, temperature=0.1) evalúa con el prompt `PROMPT_SISTEMA_EVALUACION`:
   - El LLM actúa como analista de VC especializado en IA agéntica
   - Clasifica cada noticia contra criterios estrictos de "empresa agéntica independiente"
   - Retorna: `{es_negocio_viable: bool, confianza: 0-1, razon: str}`
   - Umbral de confianza mínima: **0.6** (si es menor, se descarta automáticamente)
   - El cliente LLM se obtiene de `LLMConfig` (soporta NVIDIA, OpenAI, Gemini, Groq)

**Criterios de rechazo automático:**

- Modelos de IA en sí mismos (Claude, GPT, Gemini, Llama)
- Features de empresas grandes (Google, Microsoft, OpenAI, Anthropic)
- Papers académicos sin producto
- Wrappers o clientes de modelos
- Artículos de opinión, regulación, incidentes de seguridad

**Decisión:** No viable → descartada + log de razón | Viable → pasa a Fase 3

---

#### FASE 3 — Destilación + Validación

**Qué hace:** Transforma cada noticia viable en una idea de negocio estructurada, la valida y genera documentación narrativa.

**Sub-pasos:**

1. `destilar()` — LLM (modelo según `LLMConfig`, temperature=0.3, timeout=45s):
   - Usa `LLMConfig.client` (OpenAI SDK compatible) para interactuar con el proveedor seleccionado
   - Usa `PROMPT_SISTEMA` con el schema `INF-RAG-000 v1.1.0` completo
   - Convierte la noticia en un JSON estructurado con metadata, subagentes, orquestador y límites
   - **3 reintentos automáticos** si falla el parseo JSON o la API
   - Si agota los 3 reintentos → `ERROR: DESTILACION FALLIDA`

2. `normalizar_fecha_creacion()` — Normaliza el campo `fecha_creacion` a ISO 8601 completo:
   - Intenta rescatar formatos parciales ( `2026` → `2026-01-01T00:00:00Z`)
   - Si el formato es irreconocible, elimina el campo para no romper Pydantic

3. `normalizar_scores()` — Asegura que los scores numéricos ( `score_empresa_agentica`, `score_viabilidad`, `score_automatizacion`) sean `float` válidos o los elimina

4. `validar()` — Validación estricta con Pydantic:
   - Instancia `ContratoEmpresaAgentica(**data)` con `extra='forbid'`
   - Si hay errores de validación → `ERROR: VALIDACION FALLIDA` + log de campos rechazados

5. `generar_documento_identidad()` — Paso 4: LLM genera un documento Markdown narrativo:
   - Agrupa subagentes en squads (máx. 3 squads, máx. 12 agentes total)
   - Incluye "Runtime Topology" y "Operating Cadence" semanal
   - Se guarda como `documentos_identidad/{nombre}_{hash}.md`

**Decisión:** ValidationError → descartada + log detallado | OK → pasa a Fase 4

---

#### FASE 4 — Persistencia e Ingesta RAG

**Qué hace:** Inserta la idea validada en Supabase y dispara automáticamente el pipeline de vectorización de la identidad de la empresa.

**Sub-pasos:**

1. `generar_embedding()` — Usa `EmbeddingsConfig` (proveedor configurable):
   - **NVIDIA** (default): `nvidia/nv-embedqa-e5-v5`, 1024 dimensiones.
   - **OpenAI**: `text-embedding-3-small` (1536d) o `text-embedding-3-large` (3072d).
   - **Custom**: cualquier servicio compatible con API OpenAI.
   - Texto de entrada: `"Empresa: {nombre}. Descripción: {descripcion}. Problema: {problema}. Solución: {solucion}."`
   - **Resiliencia**: Si falla la API, la idea se inserta con `embedding = NULL` para no bloquear el pipeline.

2. `insertar_idea()` — Proceso integral en `src/vectordb/client.py`:
   - **Inserción de Idea**: `INSERT ... ON CONFLICT (hash_origen) DO NOTHING RETURNING id`.
   - **Pipeline RAG de Identidad**: Si la idea tiene un documento de identidad:
     - Registra el documento en la tabla `public.documents`.
     - Divide el texto en **chunks** ($\approx 1000$ chars con solapamiento).
     - Genera embeddings para cada chunk y los inserta en la tabla `public.document_chunks`.
   - Si hay error crítico de BD $\rightarrow$ `ERROR DB` + rollback.

3. **Respaldo local:**
   - Guarda `ideas_borrador.json` con todas las ideas procesadas.
   - Guarda `documentos_identidad/*.md` para cada idea.

---

### Pipeline de Destilación — 2 pasos internos del LLM

El proceso de destilación ( `src/llm/distilador.py`) ejecuta 2 llamadas al LLM en secuencia:

#### Paso 1 — Evaluación VC

```plain
ENTRADA:  Noticia {titulo, fuente, resumen}
PROMPT:   PROMPT_SISTEMA_EVALUACION (analista VC especializado)
MODELO:   Según LLMConfig.provider (default: llama-3.1-70b-instruct)
PARAMS:   temperature=0.1, max_tokens=200
SALIDA:   {es_negocio_viable: bool, confianza: float, razon: str}
```

#### Paso 2 — Destilación a Contrato

```plain
ENTRADA:  Noticia {titulo, fuente, url, resumen}
PROMPT:   PROMPT_SISTEMA (schema INF-RAG-000 v1.1.0, arquitectura multi-agente)
MODELO:   Según LLMConfig.provider (default: llama-3.1-70b-instruct)
PARAMS:   temperature=0.3, max_tokens=1500, timeout=45s
SALIDA:   JSON completo con metadata + subagentes + orquestador + limites
```

#### Post-procesamiento (sin LLM)

```plain
Paso 3 — Normalización: fecha_creacion → ISO 8601 | scores → float
Paso 4 — Validación:   Pydantic ContratoEmpresaAgentica (extra='forbid')
Paso 5 — Identidad:    LLM genera Markdown narrativo (squads + topology)
```

---

## ARQUITECTURA DE SPIDERS

### Visión General

El proyecto usa **4 spiders Scrapy** que se alimentan de **3 tipos de fuentes**. Los 3 spiders de API se ejecutan en paralelo y el spider genérico secuencialmente sin timeout.

#### Banco de Fuentes

| Tipo                        | Spider                                      | Fuentes                                 | Ejecución                |
| :-------------------------- | :------------------------------------------ | :-------------------------------------- | :----------------------- |
| **APIs especializadas (3)** | `hackernews` · `techcrunch` · `producthunt` | Algolia Search · RSS XML · GraphQL      | Paralelo (120s timeout)  |
| **Web scraping (24 URLs)**  | `generic`                                   | VCs, AI labs, frameworks, dev platforms | Secuencial (sin timeout) |

#### Pipeline de Items (común a todos los spiders)

Todos los spiders comparten el mismo pipeline:

1. Cada spider hace `yield NoticiaItem` con los campos: `titulo`, `resumen`, `url`, `fecha`, `fuente`, `hash_url`
2. El `DedupPipeline` mantiene un `set()` en memoria con los `hash_url` ya vistos en esta ejecución
3. Si un `hash_url` ya fue procesado → `DropItem` (descartado)
4. Si es nuevo → se agrega al set y pasa a la salida JSON

---

### HackerNews Spider

| Atributo       | Valor                                                                                     |
| :------------- | :---------------------------------------------------------------------------------------- |
| **Fuente**     | API Algolia Search ( `hn.algolia.com/api/v1/search`)                                      |
| **Método**     | 3 queries HTTP: `"agentic AI"`, `"AI agents startup"`, `"autonomous agents business"`     |
| **Resultados** | 30 hits por query                                                                         |
| **Filtro**     | Keywords en título: `agentic`, `ai agent`, `autonomous agent`, `multi-agent`, `llm agent` |
| **robotstxt**  | Desactivado (es API oficial, no scraping HTML)                                            |
| **Timeout**    | 120s (ejecución paralela)                                                                 |

---

### TechCrunch Spider

| Atributo    | Valor                                                             |
| :---------- | :---------------------------------------------------------------- |
| **Fuente**  | RSS Feed: `techcrunch.com/category/artificial-intelligence/feed/` |
| **Método**  | XPath sobre XML del RSS ( `//item`)                               |
| **Campos**  | `title`, `link`, `pubDate`, `description`                         |
| **Filtro**  | Keywords en título O resumen                                      |
| **Timeout** | 120s (ejecución paralela)                                         |

---

### ProductHunt Spider

| Atributo    | Valor                                                                                                            |
| :---------- | :--------------------------------------------------------------------------------------------------------------- |
| **Fuente**  | API GraphQL ( `api.producthunt.com/v2/api/graphql`)                                                              |
| **Método**  | POST con query GraphQL: `posts(first: 20) { edges { node { id, name, tagline, description, url, createdAt } } }` |
| **Auth**    | `Authorization: Bearer {PRODUCTHUNT_TOKEN}` desde `settings.py`                                                  |
| **Filtro**  | Keywords en nombre + descripción combinados: `agentic`, `agent`, `ai agent`, `autonomous`, `llm`                 |
| **Timeout** | 120s (ejecución paralela)                                                                                        |

---

### Generic Spider — Algoritmo de Link Discovery

El spider genérico implementa un algoritmo de descubrimiento de enlaces en 2 etapas. Se ejecuta secuencialmente sin timeout, permitiendo que complete incluso si tarda varios minutos.

#### Etapa 1 — Descubrimiento de enlaces ( `descubrir_enlaces`)

```plain
Para cada URL base (24 dominios):

1. Request inicial al dominio raíz
2. Verificar Content-Type: si NO es text/html → Saltar (log warning)
3. Extraer todos los <a href="..."> de la página
4. Para cada enlace, aplicar filtros en orden:

   ┌─────────────────────────────────────────────────┐
   │ FILTRO 1: ¿Contiene términos basura?             │
   │ /terms-of-use/, /privacy-policy/, /about/,        │
   │ /team/, /portfolio/                              │
   │ → SÍ: Descartar link                             │
   │ → NO: Continuar                                  │
   ├─────────────────────────────────────────────────┤
   │ FILTRO 2: ¿Patrón de artículo?                   │
   │ /blog/, /news/, /post/, o contiene "202"         │
   │ → NO: Descartar link                             │
   │ → SÍ: Continuar                                  │
   ├─────────────────────────────────────────────────┤
   │ FILTRO 3: ¿Mismo dominio?                        │
   │ → NO: Descartar link (solo enlaces internos)     │
   │ → SÍ: Agregar al set de enlaces limpios          │
   └─────────────────────────────────────────────────┘

5. Para cada link limpio → Request individual al artículo
```

#### Etapa 2 — Parseo de artículo ( `parse_articulo`)

```plain
Para cada artículo descubierto:

1. Extraer título: og:title > h1
2. Verificar keywords en título: ai, agent, llm, autonomous, startup
   → Si NO contiene ninguna: Descartar
3. Extraer resumen: og:description > primeros 3 <p> de <article>
4. Extraer fecha: article:published_time
5. Calcular hash_url: MD5 de la URL
6. Yield NoticiaItem
```

---

## ARQUITECTURA DE DATOS

### Contrato Principal — `ContratoEmpresaAgentica` (Pydantic v2)

El contrato `INF-RAG-000 v1.1.0` es la fuente única de verdad para la validación en todo el pipeline. Está definido en `src/contracts/models.py` con `extra='forbid'` (rechaza cualquier campo no declarado).

```plain
ContratoEmpresaAgentica
│
├── version: str                          ← Formato X.Y.Z (regex validado)
│
├── metadata: Metadata
│   ├── nombre: str (2-100 chars)         ← REQUERIDO
│   ├── descripcion: str (10-500 chars)   ← REQUERIDO
│   ├── origen: str (URL)                 ← REQUERIDO
│   ├── modelo_negocio: str?              ← SaaS, Marketplace, Freemium, etc.
│   ├── industria: str?
│   ├── fecha_creacion: datetime?
│   ├── tags: list[str]?
│   │
│   ├── problema: str?                    ← Problema detectado en el mercado
│   ├── solucion: str?                    ← Solución planteada
│   ├── idea_negocio: str?                ← Pitch del modelo operativo
│   ├── cliente_objetivo: list[str]?
│   ├── propuesta_valor: str?
│   ├── ventaja_competitiva: str?
│   ├── competidores: list[str]?
│   │
│   ├── score_empresa_agentica: float?    ← 0-100, mide dependencia de agentes
│   ├── score_viabilidad: float?          ← 0-100, madurez del mercado
│   └── score_automatizacion: float?      ← 0-100, % operación desatendida
│
├── contexto_empresa: ContextoEmpresa?    ← v1.1.0
│   ├── dominio: str?
│   ├── modelo_operacion: str?            ← Fully Agentic | Human-in-the-Loop | Semi-Autonomous
│   ├── conceptos_clave: list[str]?
│   ├── procesos_negocio: list[str]?
│   ├── integraciones: list[str]?
│   ├── herramientas_openclaw: list[str]?
│   └── memoria_requerida: str?
│
├── subagentes: list[Subagente]           ← min_length=1 (REQUERIDO)
│   └── por cada Subagente:
│       ├── id: str                       ← snake_case
│       ├── nombre: str
│       ├── rol: str
│       ├── modelo_llm: str?              ← default='auto'
│       ├── prompt_sistema: str?
│       ├── objetivo: str?
│       ├── kpi_principal: str?
│       ├── herramientas: list[str]?
│       ├── agentes_colaboradores: list[str]?  ← IDs de otros subagentes
│       └── skills: list[Skill]           ← min_length=1
│           └── por cada Skill:
│               ├── nombre: str
│               ├── descripcion: str?
│               └── parametros: dict?
│
├── orquestador: Orquestador              ← REQUERIDO
│   ├── tipo_flujo: Literal["secuencial" | "paralelo" | "condicional" | "mixto"]
│   ├── agente_entrada: str?
│   ├── agente_salida: str?
│   ├── flujo_pasos: list[str]?
│   └── prompt_orquestador: str?
│
├── limites: Limites                      ← REQUERIDO
│   ├── tope_tokens_total: int?           ← ≥ 1000
│   ├── tope_tokens_por_agente: int?      ← ≥ 500
│   ├── timeout_segundos: int?            ← ≥ 10
│   ├── max_iteraciones: int?             ← ≥ 1
│   └── tope_gasto_usd: float?            ← ≥ 0
│
└── _pipeline: dict?                      ← Metadata de control
```

---

### Flujo de Datos entre Módulos

Cada función del pipeline transforma un tipo de dato en otro. Aquí se muestra la cadena completa de transformaciones:

```plain
[Noticia dict]                              ← Entrada: {titulo, resumen, url, fecha, fuente, hash_url}
    │
    ▼ evaluar_relevancia()
[{es_negocio_viable, confianza, razon}]     ← Decisión VC binaria
    │ (si viable=true)
    ▼ destilar()
[dict JSON schema v1.1.0]                   ← Metadata + subagentes + orquestador + limites
    │
    ▼ validar()
[ContratoEmpresaAgentica]                   ← Instancia Pydantic validada
    │
    ├──► .model_dump() ──► [idea dict + _pipeline]
    │                           │
    │                           ▼ insertar_idea()
    │                      [Supabase row]   ← Con embedding vector (1024/1536/3072, según config)
    │
    └──► generar_documento_identidad()
         [str Markdown]                     ← Documento narrativo (squads + topology)
              │
              └──► se adjunta al _pipeline como "documento_identidad"
```

---

## MODELO DE BASE DE DATOS

### Esquema de Base de Datos RAG (PostgreSQL + pgvector)

El sistema utiliza una arquitectura de tres tablas para soportar la persistencia de ideas y la recuperación semántica de sus identidades.

#### 1. Tabla `ideas_negocio` (Entidad Global)

Almacena la idea de negocio destilada y su vector global.

```sql
CREATE TABLE ideas_negocio (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre        TEXT NOT NULL,
    descripcion   TEXT,
    origen        TEXT,
    fuente        TEXT,
    status        TEXT NOT NULL DEFAULT 'borrador'
                  CHECK (status IN ('borrador', 'revisada', 'publicada')),
    params_json   JSONB NOT NULL,              -- Contrato completo v1.1.0
    hash_origen   TEXT UNIQUE NOT NULL,         -- MD5 de URL (clave de deduplicación)
    quality_score FLOAT,
    documento_identidad TEXT,                   -- Markdown narrativo generado
    score_empresa_agentica FLOAT,               -- 0-100
    score_viabilidad       FLOAT,               -- 0-100
    score_automatizacion   FLOAT,               -- 0-100
    embedding     vector(N),                    -- Dimensión dinámica según proveedor (1024, 1536, 3072)
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    updated_at    TIMESTAMPTZ DEFAULT NOW()
);
```

#### 2. Tablas de Conocimiento RAG (Nuevas)

Permiten la búsqueda semántica granular sobre la identidad de la empresa.

- **`public.documents`**: Registra la metadata del documento de identidad.
  - Campos: `id`, `title`, `source`, `source_type`, `metadata` (JSONB).
- **`public.document_chunks`**: Almacena los fragmentos de texto y sus vectores.
  - Campos: `id`, `document_id` (FK), `content` (texto), `embedding` (vector), `chunk_index`, `metadata`.

### Índices

| Índice                     | Tipo          | Columna                       | Propósito                                        |
| :------------------------- | :------------ | :---------------------------- | :----------------------------------------------- |
| `idx_ideas_hash`           | UNIQUE B-tree | `hash_origen`                 | Deduplicación por URL                            |
| `idx_ideas_status`         | B-tree        | `status`                      | Filtrar por estado (borrador/revisada/publicada) |
| `idx_ideas_embedding_hnsw` | HNSW          | `embedding vector_cosine_ops` | Búsqueda semántica por similitud coseno          |

### Extensiones

- `vector` — Extensión pgvector de Supabase para soporte de vectores y distancia coseno

> La dimensión del embedding puede variar según el proveedor configurado: NVIDIA (1024), OpenAI small (1536), OpenAI large (3072). La tabla debe crearse con la dimensión correcta o usar `ALTER COLUMN embedding TYPE vector(N)`.

---

### Ciclo de Vida de una Idea

El campo `status` define una máquina de estados de 3 valores:

```plain
                  ┌─────────────┐
                  │  borrador   │ ←── Estado por defecto al insertar
                  └──────┬──────┘
                         │
            ┌────────────┼────────────┐
            ▼            │            ▼
     ┌────────────┐      │     ┌────────────┐
     │  revisada  │      │     │  publicada│
     └─────┬──────┘      │     └────────────┘
           │             │
           │ Ajustes     │
           └─────────────┘
```

- **borrador** → `revisada`: Un humano revisó y aprobó la idea
- **borrador** → `publicada`: Un humano revisó y publicó directamente
- **revisada** → `borrador`: La revisión requiere ajustes
- **revisada** → `publicada`: Aprobación final, la idea está lista para consumo público

---

## MAPA DE DEPENDENCIAS

### Dependencias entre Módulos Python (Actualizado v2.3)

Cada módulo importa solo lo que necesita. Las dependencias externas se marcan con ⬢.

```plain
main.py
├── import → src/llm/distilador.py
│   ├── import → src/contracts/models.py
│   ├── import → src/llm/nvidia_client.py (LLMConfig)
│   └── import → openai ⬢
└── import → src/vectordb/client.py
    ├── import → src/embeddings/nvidia_embedder.py (EmbeddingsConfig)
    ├── import → psycopg2 ⬢
    └── import → requests ⬢

main.py ── subprocess + ThreadPoolExecutor ──► scrapy CLI ⬢

src/llm/nvidia_client.py    ── import → openai ⬢
src/embeddings/nvidia_embedder.py ── import → requests ⬢
src/vectordb/setup.py       ── import → psycopg2 ⬢
src/utils/monitoreo_bd.py    ── import → psycopg2 ⬢
src/utils/activar_vault.py  ── import → psycopg2 ⬢
```

### Dependencias de Paquetes ( `requirements.txt`)

| Grupo                | Paquete           | Versión | Propósito                             |
| :------------------- | :---------------- | :------ | :------------------------------------ |
| **Núcleo Scrapy**    | `scrapy`          | 2.11.2  | Framework de scraping                 |
|                      | `twisted`         | 23.10.0 | Motor asíncrono de Scrapy             |
| **LLM + Validación** | `openai`          | 1.35.0  | SDK para NVIDIA/OpenAI API            |
|                      | `pydantic`        | 2.7.4   | Validación estricta de contratos      |
| **Base de Datos**    | `psycopg2-binary` | 2.9.9   | Conexión directa PostgreSQL           |
|                      | `supabase`        | 2.5.0   | SDK Supabase (REST)                   |
| **API Server**       | `fastapi`         | 0.139.2 | Framework API web                     |
|                      | `uvicorn`         | 0.51.0  | Servidor ASGI para FastAPI            |
| **Utilidades**       | `python-dotenv`   | 1.0.1   | Carga de variables de entorno         |
|                      | `requests`        | 2.32.3  | HTTP para embeddings                  |
|                      | `python-systemd`  | 235     | Integración con journald (producción) |

---

## ARQUITECTURA LLM/EMBEDDINGS MODULAR

### Visión General

Tanto el LLM como los embeddings se extrajeron a módulos de configuración independientes, permitiendo cambiar de proveedor sin modificar código.

```plain
┌──────────────────────────────────────────────────────────────────┐
│                        .env (variables de entorno)                │
│                                                                  │
│  LLM_PROVIDER=nvidia│openai│gemini│groq│custom                    │
│  LLM_MODEL=meta/llama-3.1-70b-instruct                           │
│  NVIDIA_API_KEY=...   │  OPENAI_API_KEY=...  │  LLM_API_KEY=...  │
│                                                                  │
│  EMBEDDINGS_PROVIDER=nvidia│openai│custom                        │
│  EMBEDDINGS_MODEL=nvidia/nv-embedqa-e5-v5                        │
│  EMBEDDINGS_DIMENSIONS=1024                                      │
│                                                                  │
└──────────────────────┬───────────────────────────────────────────┘
                       │
           ┌───────────┴───────────┐
           ▼                       ▼
   ┌──────────────┐       ┌──────────────────┐
   │  LLMConfig   │       │ EmbeddingsConfig │
   │              │       │                  │
   │ provider ────┤       │ provider ────────┤
   │ model    ────┤       │ model    ────────┤
   │ base_url ────┤       │ dimensions ──────┤
   │ api_key  ────┤       │ url      ────────┤
   └──────┬───────┘       │ api_key  ────────┤
          │               └────────┬─────────┘
          ▼                        ▼
   src/llm/distilador.py   src/vectordb/client.py
```

### `src/llm/nvidia_client.py` — Configuración de LLM

Clase `LLMConfig` que centraliza el proveedor, modelo, URL base y API key.

#### Proveedores Soportados

| Proveedor | Modelo Default                | Base URL                                       | API Key Env      |
| :-------- | :---------------------------- | :--------------------------------------------- | :--------------- |
| `nvidia`  | `meta/llama-3.1-70b-instruct` | `https://integrate.api.nvidia.com/v1`          | `NVIDIA_API_KEY` |
| `openai`  | `gpt-4-turbo`                 | `https://api.openai.com/v1`                    | `OPENAI_API_KEY` |
| `gemini`  | `gemini-1.5-pro`              | `https://generativelanguage.googleapis.com/v1` | `GEMINI_API_KEY` |
| `groq`    | `llama-3.1-70b-versatile`     | `https://api.groq.com/openai/v1`               | `GROQ_API_KEY`   |
| `custom`  | (especificado en `LLM_MODEL`) | `LLM_BASE_URL`                                 | `LLM_API_KEY`    |

#### API

```python
from src.llm.nvidia_client import llm_config

# Obtener cliente OpenAI SDK configurado
cliente = llm_config.client  # ← Usado por distilador.py

# Cambiar proveedor en runtime
llm_config.cambiar_provider("openai")
llm_config.cambiar_provider("nvidia")
llm_config.cambiar_provider("custom", nueva_api_key="sk-...")

# Cambiar modelo
llm_config.cambiar_modelo("gpt-4-turbo")

# Ver estado
print(llm_config.obtener_estado())
# {"provider": "openai", "model": "gpt-4-turbo", "base_url": "...", "api_key_configurada": True}
```

### `src/embeddings/nvidia_embedder.py` — Configuración de Embeddings

Clase `EmbeddingsConfig` que centraliza el proveedor, modelo, dimensiones, URL y API key.

#### Modelos Predefinidos

| Proveedor | Modelo                             | Dimensiones                             | Licencia Comercial |
| :-------- | :--------------------------------- | :-------------------------------------- | :----------------- |
| `nvidia`  | `nvidia/nv-embedqa-e5-v5`          | 1024                                    | si                 |
| `openai`  | `text-embedding-3-small`           | 1536                                    | si                 |
| `openai`  | `text-embedding-3-large`           | 3072                                    | si                 |
| `custom`  | Especificado en `EMBEDDINGS_MODEL` | Especificado en `EMBEDDINGS_DIMENSIONS` | —                  |

#### API

```python
from src.embeddings.nvidia_embedder import embeddings_config

# Generar embedding
vector = embeddings_config.generar_embedding("Empresa: Acme. Descripción: ...")

# Cambiar proveedor en runtime
embeddings_config.cambiar_provider("openai")
embeddings_config.cambiar_modelo("text-embedding-3-large", nuevas_dimensiones=3072)

# Ver estado
print(embeddings_config.obtener_estado())
# {"provider": "openai", "model": "text-embedding-3-large", "dimensions": 3072, ...}
```

### Compatibilidad

- **100% backward compatible** — si no se cambia `.env`, funciona igual que en versiones anteriores
- Todos los defaults coinciden con la configuración anterior (NVIDIA)
- Logging mejorado mostrando el proveedor activo en cada ejecución

---

## SERVICIOS EXTERNOS

### Dependencias Cloud

Avril-RAG depende de servicios externos configurables:

#### LLM (configurable vía `src/llm/nvidia_client.py`)

| Proveedor | Endpoint                               | Modelo Default                | Parámetros                                            |
| :-------- | :------------------------------------- | :---------------------------- | :---------------------------------------------------- |
| NVIDIA    | `integrate.api.nvidia.com/v1`          | `meta/llama-3.1-70b-instruct` | temperature=0.1-0.3, max_tokens=200-1500, timeout=45s |
| OpenAI    | `api.openai.com/v1`                    | `gpt-4-turbo`                 | temperature=0.1-0.3, max_tokens=200-1500              |
| Gemini    | `generativelanguage.googleapis.com/v1` | `gemini-1.5-pro`              | temperature=0.1-0.3, max_tokens=200-1500              |
| Groq      | `api.groq.com/openai/v1`               | `llama-3.1-70b-versatile`     | temperature=0.1-0.3, max_tokens=200-1500              |
| Custom    | Configurable vía `LLM_BASE_URL`        | Configurable vía `LLM_MODEL`  | Configurable                                          |

#### Embeddings (configurable vía `src/embeddings/nvidia_embedder.py`)

| Proveedor | Endpoint                          | Modelo Default                      | Dimensiones                              |
| :-------- | :-------------------------------- | :---------------------------------- | :--------------------------------------- |
| NVIDIA    | `integrate.api.nvidia.com/v1`     | `nvidia/nv-embedqa-e5-v5`           | 1024                                     |
| OpenAI    | `api.openai.com/v1`               | `text-embedding-3-small`            | 1536                                     |
| Custom    | Configurable vía `EMBEDDINGS_URL` | Configurable vía `EMBEDDINGS_MODEL` | Configurable vía `EMBEDDINGS_DIMENSIONS` |

#### Supabase PostgreSQL

| Uso                | Mecanismo                   | Detalle                                           |
| :----------------- | :-------------------------- | :------------------------------------------------ |
| Inserción          | `psycopg2` conexión directa | `INSERT ... ON CONFLICT (hash_origen) DO NOTHING` |
| Deduplicación      | Restricción UNIQUE          | `hash_origen TEXT UNIQUE NOT NULL`                |
| Búsqueda semántica | Índice HNSW                 | `embedding <=> query_vector` (cosine distance)    |
| Conteo / Dashboard | Consultas SQL               | `SELECT COUNT(*) ... WHERE status = ?`            |

**Autenticación:** `SUPABASE_CONN` (cadena de conexión PostgreSQL completa)

#### 27+ Fuentes Web (vía Scrapy)

| Tipo             | Ejemplos                                                                                                                                                                                                                                                                              |
| :--------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **APIs**         | Algolia Search (Hacker News), GraphQL (Product Hunt)                                                                                                                                                                                                                                  |
| **RSS**          | TechCrunch AI Feed                                                                                                                                                                                                                                                                    |
| **Web scraping** | 24 dominios: VCs (a16z, Sequoia, Bessemer, NFX, Conviction, Lightspeed), AI labs (OpenAI, Anthropic, Google), frameworks (CrewAI, LangChain, LlamaIndex, AutoGen), dev platforms (GitHub, Y Combinator, Hugging Face ×2, Replit, Cursor, Devin, Cognition AI, Product Hunt, Cognosys) |

---

## ARQUITECTURA DE DESPLIEGUE

### Entorno de Producción — VPS Linux + systemd

```plain
 VPS LINUX
│
├── systemd
│   ├── avril-rag.timer
│   │   └── OnCalendar=Friday 12:00:00 UTC
│   │       Persistent=true  ← Si el servidor estaba apagado, ejecuta al reiniciar
│   │
│   └── avril-rag.service
│       ├── ExecStart=python3 main.py
│       ├── WorkingDirectory=/opt/avril-rag
│       └── EnvironmentFile=/opt/avril-rag/.env
│
├── /opt/avril-rag/
│   ├── .venv/                  ← Python 3.12 venv
│   ├── main.py                 ← Código (git clone)
│   ├── src/                    ← Lógica modular (llm, embeddings, vectordb, etc.)
│   ├── requirements.txt        ← pip install ejecutado
│   └── .env                    ← Credenciales (NVIDIA_API_KEY, SUPABASE_*, etc.)
│
└── Logging
    ├── journalctl -u avril-rag.service -f   ← systemd journal
    └── /opt/avril-rag/avril-rag.log          ← Archivo en disco (rotación manual)
```

### Comunicación con servicios cloud

```plain
                      ┌────────────────────────────┐
VPS ── HTTPS ──►      │ LLM (configurable)         │
                      │ ├── NVIDIA API              │
                      │ ├── OpenAI API  (alternativo)│
                      │ ├── Gemini API (alternativo) │
                      │ ├── Groq API   (alternativo) │
                      │ └── Custom URL  (alternativo)│
                      └────────────────────────────┘

                      ┌────────────────────────────┐
VPS ── HTTPS ──►      │ Embeddings (configurable)  │
                      │ ├── NVIDIA nv-embedqa-e5-v5 │
                      │ ├── OpenAI text-embedding-3  │
                      │ └── Custom URL               │
                      └────────────────────────────┘

VPS ── psycopg2 SSL ──► Supabase PostgreSQL
```

---

## API REST (Servidor FastAPI)

### Visión General

El proyecto incluye un servidor API construido con **FastAPI** que actúa como puente entre la base de datos Supabase y aplicaciones frontend externas (ej. dashboards en Vercel).

### Arquitectura del Servidor

```plain
┌─────────────────────────────────────────────────────────┐
│  src/api/server.py                                      │
│                                                         │
│  FastAPI (ASGI) + Uvicorn                               │
│  ├── CORS Middleware (allow_origins=["*"])              │
│  └── Cliente Supabase (supabase-py)                     │
│                                                         │
│  Endpoint:                                              │
│  └── GET /api/blueprints/random                         │
│      └── Retorna 3 ideas aleatorias (BlueprintCard)    │
└─────────────────────────────────────────────────────────┘
```

### Endpoint Principal

#### `GET /api/blueprints/random`

**Descripción:** Retorna 3 ideas de negocio aleatorias extraídas de la tabla `ideas_negocio`, formateadas como tarjetas listas para consumir desde un frontend.

**Flujo de datos:**

1. Consulta los últimos 50 registros de `ideas_negocio` en Supabase.
2. Selecciona 3 registros de forma aleatoria (sin repetición).
3. Extrae datos anidados del campo `params_json` (metadata, subagentes).
4. Mapea los datos al modelo `BlueprintCard` (Pydantic).
5. Retorna un JSON estructurado con `status` y `data`.

**Modelo de Respuesta (`BlueprintCard`):**

| Campo                | Tipo        | Descripción                                                      |
| :------------------- | :---------- | :--------------------------------------------------------------- |
| `id`                 | `str`       | UUID de la idea en Supabase                                      |
| `nombre_empresa`     | `str`       | Nombre de la empresa/idea                                        |
| `categoria`          | `str`       | Industria (extraído de `metadata.industria`)                     |
| `score`              | `int`       | Score de empresa agéntica (0-100)                                |
| `cliente_ideal`      | `str`       | Lista de clientes objetivo (join de `metadata.cliente_objetivo`) |
| `problema`           | `str`       | Problema detectado (extraído de `metadata.problema`)             |
| `oferta_inicial`     | `str`       | Descripción o propuesta de valor                                 |
| `agentes_necesarios` | `List[str]` | Nombres de los subagentes (extraído de `subagentes`)             |

**Ejemplo de respuesta:**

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

### Configuración Requerida

El servidor requiere las siguientes variables de entorno (ya documentadas en la sección correspondiente):

- `SUPABASE_URL` — Endpoint REST de Supabase
- `SUPABASE_KEY` — API key anon/public de Supabase

### Ejecución del Servidor

```bash
# Desarrollo (con recarga automática)
uvicorn src.api.server:app --reload --port 8000

# Producción
uvicorn src.api.server:app --host 0.0.0.0 --port 8000
```

> **Nota de seguridad:** En producción, se recomienda cambiar `allow_origins=["*"]` por el dominio específico del frontend (ej. `["https://mi-dashboard.vercel.app"]`).

---

### Cronograma de Ejecución Semanal

```plain
LUNES    ░░░░░░░░░░░░░░░░░░░░░░  En espera
MARTES   ░░░░░░░░░░░░░░░░░░░░░░  En espera
MIÉRCOLES ░░░░░░░░░░░░░░░░░░░░░░  En espera
JUEVES   ░░░░░░░░░░░░░░░░░░░░░░  En espera
VIERNES  12:00 PM UTC             ████████ TIMER DISPARA
                                  ████████ PIPELINE EN EJECUCIÓN (scraping paralelo 3.3x)
SÁBADO    ░░░░░░░░░░░░░░░░░░░░░░  En espera
DOMINGO  ░░░░░░░░░░░░░░░░░░░░░░  En espera
```

---

## FLUJO DE SEÑALES Y ERRORES

### Manejo de Errores en el Pipeline — Árbol de Decisión

Cada noticia atraviesa un árbol de decisión con 8 puntos de control. Aquí se documentan todas las ramas, los logs emitidos y el nivel de severidad.

```plain
ENTRADA: Noticia del scraping
│
├── ① tiene_contenido_util()
│   ├──  resumen == título o len(resumen) ≤ len(título)+20
│   │   └──► Descartar — SIN LOG (silencio, descarte implícito)
│   │
│   └──  Contenido útil
│       │
│       ├── ② evaluar_relevancia() — LLM (vía LLMConfig)
│       │   ├──  JSON inválido / Error de API
│       │   │   └──►  WARNING — retorna no_viable
│       │   │
│       │   └──  Respuesta OK
│       │       │
│       │       └── ③ ¿es_negocio_viable + confianza ≥ 0.6?
│       │           ├──  No viable o confianza < 0.6
│       │           │   └──► ℹ INFO — razón del descarte
│       │           │
│       │           └──  Viable
│       │               │
│       │               └── ④ destilar() — LLM (vía LLMConfig, 3 reintentos máx)
│       │                   ├──  3 fallos (timeout / JSON inválido / error API)
│       │                   │   └──►  ERROR — "DESTILACION FALLIDA"
│       │                   │
│       │                   └──  JSON OK
│       │                       │
│       │                       └── ⑤ validar() — Pydantic
│       │                           ├──  ValidationError
│       │                           │   └──►  ERROR — "VALIDACION FALLIDA"
│       │                           │       + DEBUG: datos rechazados (truncados)
│       │                           │
│       │                           └──  Contrato OK
│       │                               │
│       │                               └── ⑥ generar_embedding() — vía EmbeddingsConfig
│       │                                   ├──  Fallo (sin API key / timeout / dimensión incorrecta)
│       │                                   │   └──►  WARNING — INSERT sin embedding
│       │                                   │
│       │                                   └──  Dimensiones correctas (1024/1536/3072 según config)
│       │                                       └──►  INFO — Embedding generado
│       │                                               │
│       │                                               └── ⑦ INSERT INTO ideas_negocio
│       │                                                   ├── ON CONFLICT → sin fila retornada
│       │                                                   │   └──►  INFO — "DEDUP" (ya existe)
│       │                                                   │
│       │                                                   ├── RETURNING id → fila retornada
│       │                                                   │   └──►  INFO — "INSERT OK" (ID: X)
│       │                                                   │
│       │                                                   └──  Error de BD
│       │                                                       └──►  ERROR — "ERROR DB"
│       │                                                           + rollback
│       │
│       └── ⑧ Fin del pipeline
│           └──►  INFO — "Pipeline completado exitosamente."
```

### Niveles de Log

| Nivel     | Significado                                  | Ejemplos en el pipeline                                                                |
| :-------- | :------------------------------------------- | :------------------------------------------------------------------------------------- |
| `ERROR`   | Fallo crítico que impide procesar la noticia | Destilación fallida, validación Pydantic fallida, error de BD                          |
| `WARNING` | Degradación no bloqueante                    | Embedding no generado, API respondió con formato inesperado                            |
| `INFO`    | Hito normal del pipeline                     | Spider terminó, INSERT OK, DEDUP, pipeline completado, proveedor LLM/embeddings activo |
| `DEBUG`   | Detalle para diagnóstico                     | Datos rechazados por Pydantic (truncados), systemd no disponible                       |

---

## VARIABLES DE ENTORNO

| Variable                | Módulos que la usan                                                                                          | Propósito                                                     |
| :---------------------- | :----------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------ |
| `LLM_PROVIDER`          | `src/llm/llm_config.py` → `src/llm/distilador.py`                                                         | Proveedor LLM: `nvidia`, `openai`, `gemini`, `groq`, `custom` |
| `LLM_MODEL`             | `src/llm/llm_config.py` → `src/llm/distilador.py`                                                         | Modelo específico (default: `meta/llama-3.1-70b-instruct`)    |
| `NVIDIA_API_KEY`        | `src/llm/llm_config.py`, `src/embeddings/nvidia_embedder.py`                                              | API key para NVIDIA (provider=nvidia)                         |
| `OPENAI_API_KEY`        | `src/llm/llm_config.py`, `src/embeddings/nvidia_embedder.py`                                              | API key para OpenAI (provider=openai)                         |
| `GEMINI_API_KEY`        | `src/llm/llm_config.py`                                                                                   | API key para Gemini (provider=gemini)                         |
| `GROQ_API_KEY`          | `src/llm/llm_config.py`                                                                                   | API key para Groq (provider=groq)                             |
| `LLM_BASE_URL`          | `src/llm/llm_config.py`                                                                                   | URL base para provider=custom                                 |
| `LLM_API_KEY`           | `src/llm/llm_config.py`                                                                                   | API key para provider=custom                                  |
| `EMBEDDINGS_PROVIDER`   | `src/embeddings/nvidia_embedder.py` → `src/vectordb/client.py`                                               | Proveedor embeddings: `nvidia`, `openai`, `custom`            |
| `EMBEDDINGS_MODEL`      | `src/embeddings/nvidia_embedder.py`                                                                          | Modelo específico                                             |
| `EMBEDDINGS_DIMENSIONS` | `src/embeddings/nvidia_embedder.py`                                                                          | Dimensiones del vector (default: 1024)                        |
| `SUPABASE_URL`          | `supabase` (SDK)                                                                                             | Endpoint REST de Supabase                                     |
| `SUPABASE_KEY`          | `supabase` (SDK)                                                                                             | API key anon/public de Supabase                               |
| `SUPABASE_CONN`         | `src/vectordb/setup.py`, `src/vectordb/client.py`, `src/utils/monitoreo_bd.py`, `src/utils/activar_vault.py` | Cadena de conexión PostgreSQL directa                         |

### Ejemplos de `.env`

**Desarrollo rápido (NVIDIA, default):**

```bash
LLM_PROVIDER=nvidia
LLM_MODEL=meta/llama-3.1-70b-instruct
NVIDIA_API_KEY=nvapi-...
EMBEDDINGS_PROVIDER=nvidia
EMBEDDINGS_MODEL=nvidia/nv-embedqa-e5-v5
EMBEDDINGS_DIMENSIONS=1024
SUPABASE_CONN=postgresql://...
```

**Producción con OpenAI:**

```bash
LLM_PROVIDER=openai
LLM_MODEL=gpt-4-turbo
OPENAI_API_KEY=sk-...
EMBEDDINGS_PROVIDER=openai
EMBEDDINGS_MODEL=text-embedding-3-large
EMBEDDINGS_DIMENSIONS=3072
SUPABASE_CONN=postgresql://...
```

---

## AUTENTICACIÓN JWT (INTEGRACIÓN LAUNCH)

La API expone endpoints internos protegidos con **JWT firmados con RS256** (asimetría de llaves). El flujo es el siguiente:

- **Avril-RAG (servidor):** conserva la **llave pública (`public_key.pem`)** y solo la usa para *verificar* la firma de los tokens. Este archivo sí está versionado en el repositorio.
- **Launch (cliente):** recibe la **llave privada (`private_key.pem`)** y la usa para *firmar* los tokens JWT antes de cada petición.

> **⚠️ Importante:** la `private_key.pem` **nunca debe subirse al repositorio** (ni en este documento). Se entrega únicamente por un canal seguro (gestor de secretos, correo encriptado o comunicación directa) al equipo responsable de Launch. Si se expone, terceros podrían falsificar peticiones a la API.

Detalle técnico de construcción de tokens, claims y endpoints protegidos: ver `docs/INTEGRACION_LAUNCH.md`.

---

## FLUJO DE COMANDOS

### Setup Inicial

```bash
# 1. Entorno virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependencias
pip install -r requirements.txt

# 3. Configuración
cp .env.example .env
# Editar .env con las credenciales reales
# (configurar LLM_PROVIDER, EMBEDDINGS_PROVIDER, etc.)

# 4. Base de datos
python3 src/vectordb/setup.py
```

### Ejecución

```bash
# Pipeline completo (scraping paralelo automático)
python3 main.py

# Pipeline con límite de noticias (testing)
python3 main.py --limite 5

# Spiders individuales (desarrollo)
scrapy crawl hackernews
scrapy crawl techcrunch
scrapy crawl producthunt
scrapy crawl generic -a urls_file=urls_fuentes.json

# Cambiar proveedor LLM/embeddings en runtime
python3 config_switcher.py openai
python3 config_switcher.py nvidia

# Dashboard de BD
python3 src/utils/monitoreo_bd.py
```

### Despliegue en Producción

```bash
# Copiar archivos de systemd
sudo cp avril-rag.service avril-rag.timer /etc/systemd/system/
sudo systemctl daemon-reload

# Activar el timer
sudo systemctl enable avril-rag.timer
sudo systemctl start avril-rag.timer

# Verificar
sudo systemctl list-timers avril-rag.timer

# Monitorear logs
sudo journalctl -u avril-rag.service -f
sudo journalctl -u avril-rag.service -n 50
```

---

## RESUMEN DE FUENTES

| Tipo                  | Spider        | Formato               | Fuentes        | Ejecución                |
| :-------------------- | :------------ | :-------------------- | :------------- | :----------------------- |
| **API especializada** | HackerNews    | Algolia Search API    | 1 (3 queries)  | Paralelo (120s)          |
| **RSS**               | TechCrunch    | XML Feed              | 1              | Paralelo (120s)          |
| **GraphQL**           | ProductHunt   | API v2                | 1              | Paralelo (120s)          |
| **Web scraping**      | Generic       | HTML + link discovery | 24 URLs        | Secuencial (sin timeout) |
| **TOTAL**             | **4 spiders** |                       | **27 fuentes** | —                        |

### Fuentes del Spider Genérico (24 URLs)

| Categoría          | Fuentes                                                                                         |
| :----------------- | :---------------------------------------------------------------------------------------------- |
| **VCs y empresas** | a16z, Sequoia, Bessemer, NFX, Conviction, Lightspeed                                            |
| **AI Labs**        | OpenAI Blog, Anthropic News, Google AI, Google Research                                         |
| **Frameworks AI**  | CrewAI, LangChain, LlamaIndex, AutoGen                                                          |
| **Dev platforms**  | GitHub Trending, Y Combinator, Hugging Face (×2), Replit, Cursor, Devin/OpenHands, Cognition AI |
| **Extra**          | Hacker News Home, Product Hunt, Cognosys                                                        |

---
