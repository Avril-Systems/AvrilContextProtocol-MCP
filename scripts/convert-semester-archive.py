#!/usr/bin/env python3
"""One-off: PDF/DOCX/MD from archive → MCP content/research/semester-2026-s1/."""
from __future__ import annotations

from pathlib import Path
from pypdf import PdfReader

ARCHIVE = Path("/Users/brahma101/Projects/Work/Avril/archive/semester-2026-s1")
MCP = Path(__file__).resolve().parents[1] / "content/research/semester-2026-s1"


def extract_pdf(pdf: Path) -> str:
    r = PdfReader(str(pdf))
    parts = []
    for page in r.pages:
        t = page.extract_text() or ""
        if t.strip():
            parts.append(t)
    return "\n\n".join(parts)


def extract_docx(docx: Path) -> str:
    from docx import Document

    doc = Document(str(docx))
    lines = []
    for p in doc.paragraphs:
        if p.text.strip():
            lines.append(p.text)
    return "\n\n".join(lines)


def write_md(
    out: Path,
    title: str,
    source: str,
    emitted: str,
    lab_sot: str,
    staleness: str,
    body: str,
    *,
    skip_header: bool = False,
) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    if skip_header:
        out.write_text(body, encoding="utf-8")
        return
    header = f"""# {title}

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `{source}`  
**Emitted:** {emitted}  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `{lab_sot}`  
**Staleness:** {staleness}

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

"""
    out.write_text(header + body, encoding="utf-8")


def prefix_existing(body: str, meta: dict) -> str:
    if body.startswith("**Status:**"):
        return body
    return (
        f"**Status:** HISTORICAL — {meta.get('note', 'entregable equipo')}\n"
        f"**Source:** `{meta['source']}`\n"
        f"**Lab SoT:** `{meta['lab_sot']}`\n"
        f"**Staleness:** {meta['staleness']}\n\n---\n\n"
        + body
    )


PDF_JOBS = [
    # launch
    (
        "launch",
        ARCHIVE / "launch-openclaw/API-005-DESPLIEGUE_Reporte_Entregable.pdf",
        "API-005-DESPLIEGUE.md",
        "2026-06-24",
        "docs/specs/launcher-flujo-a-b.md",
        "Reporte inicial API async; partes obsoletas según nota del PDF.",
    ),
    (
        "launch",
        ARCHIVE / "launch-openclaw/Contrato.pdf",
        "CONTRATO-EMPRESA-SCHEMA.md",
        "2026-06",
        "docs/specs/launcher-flujo-a-b.md",
        "ContratoEmpresaSchema Zod; provisioner compartido Flujo A/B.",
    ),
    (
        "launch",
        ARCHIVE / "launch-openclaw/FLUJO-API.pdf",
        "FLUJO-API-flujo-b.md",
        "2026-07",
        "docs/specs/launcher-flujo-a-b.md",
        "Flujo B / Generate Opportunities; Lab comercial = Flujo A.",
    ),
    (
        "launch",
        ARCHIVE / "launch-openclaw/INF-GATEW-004-FINAL - V2.pdf",
        "INF-GATEW-004.md",
        "2026-06",
        "docs/specs/lab-seat-durability-and-memory.md",
        "Gateway last-good, estabilidad 43h.",
    ),
    (
        "launch",
        ARCHIVE / "launch-openclaw/REPORTE_ESTUDIO-OPENCLAW-004.pdf",
        "ESTUDIO-OPENCLAW-004.md",
        "2026-06-15",
        "docs/specs/lab-seat-durability-and-memory.md",
        "Soul/memory/skills en OpenClaw 2026.6.1.",
    ),
    (
        "launch",
        ARCHIVE / "launch-openclaw/LAUNCHOPENCLAW-DOCUMENTACION-COMPLETA.pdf",
        "LAUNCHOPENCLAW-OVERVIEW.md",
        "2026-08",
        "docs/specs/launcher-flujo-a-b.md",
        "Overview LaunchOpenClaw v1.0; comparar con código actual.",
    ),
    # integration
    (
        "integration",
        ARCHIVE / "integration/INT-001-CONTRATO .pdf",
        "INT-001-CONTRATO-integracion-v51.md",
        "2026-08",
        "docs/specs/launcher-flujo-a-b.md",
        "Plan integración Flujo B v5.1.",
    ),
    (
        "integration",
        ARCHIVE / "integration/INT-005-E2E-FALLOS (Generate Opportunities).pdf",
        "INT-005-E2E-FALLOS.md",
        "2026-08",
        "docs/specs/product-flows-and-roadmap.md",
        "36 escenarios E2E Flujo B; Stripe test.",
    ),
    # avril-rag
    (
        "avril-rag",
        ARCHIVE / "avril-rag/Documentacion.pdf",
        "AVRIL-RAG-PIPELINE-DOCUMENTACION.md",
        "2026-07",
        "docs/specs/launcher-flujo-a-b.md",
        "Producto Avril-RAG scraping; no es Knowledge MCP corporativo.",
    ),
    (
        "avril-rag",
        ARCHIVE / "avril-rag/API.pdf",
        "AVRIL-RAG-API-REST.md",
        "2026-07",
        "docs/specs/launcher-flujo-a-b.md",
        "FastAPI JWT RS256; integración Launch cliente.",
    ),
    (
        "avril-rag",
        ARCHIVE / "avril-rag/INF-RAG-000 — Contrato de Parámetros para Empresas Agénticas.pdf",
        "INF-RAG-000-CONTRATO-PARAMETROS.md",
        "2026-06",
        "docs/specs/launcher-flujo-a-b.md",
        "Contrato parámetros ideas agénticas (Flujo B).",
    ),
]

DOCX_JOBS = [
    (
        "upp-security",
        ARCHIVE / "upp-security/Manual_Security_Readiness_1.2_AvrilLab.docx",
        "UPP-MANUAL-SECURITY-READINESS-1.2-AVRIL-LAB.md",
        "n/a",
        "docs/specs/README.md",
        "Formación UPP G2; no bloquea Contabo/Lab runtime.",
    ),
    (
        "upp-security",
        ARCHIVE / "upp-security/Manual_Security_Readiness_1.3_16_Actividades.docx",
        "UPP-MANUAL-SECURITY-READINESS-1.3-16-ACTIVIDADES.md",
        "n/a",
        "docs/specs/README.md",
        "16 actividades security readiness.",
    ),
]

MD_COPY = [
    (
        "integration",
        ARCHIVE / "integration/DEPLOY_STATUS_TOASTS.md",
        "INT-005-DEPLOY-STATUS-TOASTS.md",
        {
            "source": "archive/semester-2026-s1/integration/DEPLOY_STATUS_TOASTS.md",
            "lab_sot": "docs/specs/product-flows-and-roadmap.md",
            "staleness": "UI toasts deploy Generate Opportunities.",
            "note": "INT-005 UI toasts",
        },
    ),
    (
        "avril-rag",
        ARCHIVE / "integration/Documentacion.md",
        "INF-RAG-001-DOCUMENTACION.md",
        {
            "source": "archive/semester-2026-s1/integration/Documentacion.md",
            "lab_sot": "docs/specs/launcher-flujo-a-b.md",
            "staleness": "Markdown hermano de Documentacion.pdf; puede solapar.",
            "note": "INF-RAG-001 corpus negocio",
        },
    ),
]


def main() -> None:
    for folder, pdf, name, emitted, lab_sot, stale in PDF_JOBS:
        if not pdf.exists():
            print(f"SKIP missing {pdf}")
            continue
        out = MCP / folder / name
        rel = pdf.relative_to(ARCHIVE.parent)
        body = extract_pdf(pdf)
        write_md(
            out,
            name.replace(".md", ""),
            f"archive/{rel.as_posix()}",
            emitted,
            lab_sot,
            stale,
            body,
        )
        print(f"PDF → {out}")

    for folder, docx, name, emitted, lab_sot, stale in DOCX_JOBS:
        if not docx.exists():
            print(f"SKIP missing {docx}")
            continue
        out = MCP / folder / name
        rel = docx.relative_to(ARCHIVE.parent)
        body = extract_docx(docx)
        write_md(
            out,
            name.replace(".md", ""),
            f"archive/{rel.as_posix()}",
            emitted,
            lab_sot,
            stale,
            body,
        )
        print(f"DOCX → {out}")

    for folder, src, name, meta in MD_COPY:
        if not src.exists():
            continue
        out = MCP / folder / name
        body = prefix_existing(src.read_text(encoding="utf-8"), meta)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
        print(f"MD → {out}")

    index = MCP / "00-semester-archive-index.md"
    index.write_text(
        """# Semester archive index (2025–2026 team deliverables)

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
""",
        encoding="utf-8",
    )
    print(f"INDEX → {index}")


if __name__ == "__main__":
    main()