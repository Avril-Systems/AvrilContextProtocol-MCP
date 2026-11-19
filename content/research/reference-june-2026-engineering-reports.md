# Reference: the June 2026 engineering reports (team cycle 1)

**Status:** reference — the deliverables an agent-team cycle produced, and why they mattered
**Date recorded:** 2026-11-02
**Originals:** `~/Projects/Work/Avril/archive/semester-2026-s1/launch-openclaw/` (PDFs; organized Nov 2026)  
**Searchable corpus:** `research/semester-2026-s1/` in this repo — see `00-semester-archive-index.md`  
**Lab pointer:** `Lab-Avril-Life/docs/references/semester-2026-team-deliverables.md`

## Why this file exists

An earlier team produced six technical reports that **directly accelerated** Lab to its first
happy path, three months before it was reached. Their value was not documentation for its own
sake: each one removed a guess we were about to make.

When assigning work to a new team, these are the *shape* of deliverable to ask for.

## The reports and what each one settled

| Report | Question it answered | How we used it |
|---|---|---|
| `INF-CONSUMO-003` | How much RAM/CPU does one agent really need? | Measured **770 MB working set**, recommended heap **768 MB**, limit **1 GB**, **4–5 seats per 8 GB VPS** |
| `STRESS TEST EN INFRAESTRUCTURA OPENCLAW` | What happens with 3 concurrent instances? | Peak **829 MB/container**; OOM killer only below **256 MiB**; GC healthy over 43 h |
| `INF-CAMBIOS-002` | Which exact resource parameters were applied? | The parameter set including `mem_reservation: 768m` |
| `INF-GATEW-004-FINAL` | Is the gateway stable over days? | 43 h longitudinal run; `last-good` recovery; lane isolation; **203 MB at 512 MiB cap** |
| `API-005-DESPLIEGUE` | How does async provisioning work? | Deployment store, logger, cleanup semantics |
| `API-006-ADQUISICION-VPS` | How does the fleet grow? | `capacity-guard.ts` owns auto-provision, not the request path |

**Observability wiring (Grafana/Prometheus compose):** see `research/openclaw-observability-stack-runbook.md` — not in the PDFs alone.

## The lesson that cost us real money

**Those measurements existed, and we overrode them without noticing.**

On 2026-11-01, commit `47f28d1` — subject *"Fix remote seat TLS"* — silently raised the heap
`768 → 1792` and the limit `1g → 2.5g`, and tripled the healthcheck grace period. It was a
band-aid for a slow bootstrap, not a measurement.

Then `lab-vps-capacity.md` documented the band-aid as **"locked"**. The measured value sat in PDFs
until **2026-11-19**, when the semester archive was ingested into `semester-2026-s1/` and linked
from Lab specs (still **HISTORICAL** — verify against current Contabo / composer before acting).

Two consequences followed:

1. Every seat ran at **87 %** of its memory limit for a month.
2. The seat deployed **4–7 subagents** for a product that sells **one agent**.

Both were fixed in stage C2 on 2026-11-02, by re-deriving from the June measurements.

## What to ask a new team for

The pattern behind the six reports:

| Property | Why it worked |
|---|---|
| **One question per report** | Each answered something we were about to guess |
| **Measured, not estimated** | Numbers from cAdvisor/Prometheus, with the methodology written down |
| **Actionable recommendation** | Not "here are graphs" but "set heap to 768" |
| **Reproducible** | Named the commands and the host |
| **A conclusion section** | Someone could read only that and act |

A deliverable that says *"I tested it and it seems fine"* has none of these properties.

## Anti-pattern observed later

A later manual (`Security Readiness 1.2`) asked for a control matrix built from a **15-day-old
snapshot**. By the time it was written, that snapshot had at least six verified deviations. The
matrix would have described a system that no longer existed.

**A report is only as good as the freshness of its baseline.** Always state the measurement date
and re-measure before building on it.
