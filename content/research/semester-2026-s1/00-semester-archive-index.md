# Semester archive index (2025–2026 team deliverables)

**Status:** INDEX — mapa de carpetas; no sustituye `get_current_state`  
**Source:** `archive/INVENTARIO-SEMESTRE-2026-S1.md`  
**Lab SoT:** specs en `Lab-Avril-Life/docs/specs/` para decisiones de prod

---

## Carpetas en este namespace

| Carpeta | Contenido |
|---------|-----------|
| `launch/` | LaunchOpenClaw, infra, medición RAM, VPS, Flujo A (+ overview), gateway |
| `integration/` | Cruce Lab/RAG/Front: INT-001, INT-005, JWT integración, toasts UI |
| `avril-rag/` | Pipeline scraping, API FastAPI, contrato parámetros ideas |
| `upp-security/` | Manuales UPP G2 security readiness |

## Observabilidad (Grafana / Prometheus)

PDFs INF-CONSUMO y STRESS describen **uso** del stack; el cableado (compose, scrape jobs, datasource) está en **`research/openclaw-observability-stack-runbook.md`**.

## Regla de lectura

- **Producto comercial hoy:** Flujo A (`INF-FLUJO-A`, `launcher-flujo-a-b.md`) — Lab no llama RAG.
- **Números de memoria:** `INF-CONSUMO-003`, `STRESS-TEST`, `INF-CAMBIOS-002` son evidencia junio 2026; comparar con Contabo 2.5g y specs Lab actuales.
- **Flujo B:** carpeta `avril-rag/` + `FLUJO-API` + `INT-*` — no confundir con rent Lab.

## Archivos launch (orden sugerido)

1. `LAUNCHOPENCLAW-OVERVIEW.md` — mapa general  
2. `INF-CONSUMO-003.md` / `STRESS-TEST-openclaw-infra.md` / `INF-CAMBIOS-002.md`  
3. `INF-GATEW-004.md` / `ESTUDIO-OPENCLAW-004.md`  
4. `DESPLIEGUE-MULTI-VPS.md` / `API-006-ADQUISICION-VPS.md`  
5. `INF-FLUJO-A-DEPLOY-FORM-LAUNCHOPENCLAW.md` / `CONTRATO-EMPRESA-SCHEMA.md`  
6. `API-005-DESPLIEGUE.md` / `FLUJO-API-flujo-b.md`
