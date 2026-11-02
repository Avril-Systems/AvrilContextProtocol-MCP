# Avril Current State

**Status:** CURRENT  
**Last verified:** 2026-11-02 (after stage C2 · Consolidación Lab)  
**Repositories audited:** `Lab-Avril-Life` (formerly `Avril-Agentes-Landing`), `Avril-Dashboard`, `LaunchOpenClaw`, `LaunchHermes`, `avril-life-main`

## Current product hierarchy

- **CURRENT product:** Agent Launcher / Avril Lab
- **CURRENT infrastructure:** LaunchOpenClaw **and LaunchHermes** (two engines, same provisioner)
- **EXPERIMENTAL implementation:** Avril Dashboard / Company OS prototype
- **THESIS:** human-owned agentic companies and Agentic Company OS

## Verified capability as of 2026-11-02

**The `pay → ready` flow is PROVEN, not unknown.** Two complete end-to-end runs closed with
zero incidents:

| Engine | Result | Peak memory |
|---|---|---|
| OpenClaw | **10/10** | 1 155 MB of 2 560 (45 %) |
| Hermes | **10/10** | within budget |

A Lab seat now provisions **one agent** — what the product actually sells. Before stage C2 the
launcher silently seeded 4–7 subagents, peaking at 87 % of the container limit.

## What changed in stage C2 (2026-11-01/02)

| Area | Before | After |
|---|---|---|
| Seat topology | 1 seat sold, 4–7 subagents deployed | **1 agent** (multi-agent behind `departments`, reserved for F2) |
| Memory budget | host RAM visible to Node (7.9 GB) → 87 % peak | derived from the **cgroup limit** → 45 % peak |
| Hermes limits | hardcoded `1g`, no `NODE_OPTIONS` | `HERMES_MEM_LIMIT` + heap clamp + reservation |
| Public routing | `avril.life` / `avril.systems` fell over during deploys | automated host-coverage gate (`check-caddy-hosts.sh`) |
| Backup | none offsite | **encrypted offsite** (Cloudflare R2 + GPG), restore decrypted by the operator off-host |
| Deploy | rsync only, master not reproducible | git-synced source + artifact assertions + **engine parity gate** (15 rules) |

Canonical record: `Lab-Avril-Life/docs/specs/c2-consolidacion-lab.md`.

## Public domain surfaces (ADR-003)

| Domain | Role | Repo / status |
|---|---|---|
| `avril.life` | Brand hub — cinematic landing → CTA Lab; **finished visual reference** (ADR-004) | `avril-life-main` (BUILT; VPS + Caddy) |
| `lab.avril.life` | Commercial Lab product | `Lab-Avril-Life` — GitHub `Avril-Systems/Lab-Avril-Life` (formerly `Avril-Agentes-Landing`) |
| `agentes.avril.life` | Legacy Lab hostname | Redirect 301 → `lab.avril.life` |
| `avril.systems` | Company / B2B site | `avril-systems-main` (running on the VPS; deploy path not audited) |
| `app.avril.life` | Company OS prototype | `Avril-Dashboard` |

Visitor rule: agent now → Lab; brand door → `avril.life`; company/B2B → `avril.systems`; Company OS exploration → `app.avril.life` (not the commercial headline).

## Avril Agent Launcher / Lab

Implemented across `Lab-Avril-Life` + `LaunchOpenClaw` + `LaunchHermes`. Canonical public hostname:
**`lab.avril.life`**.

Verified flow:

```
Lab wizard → Stripe Checkout → webhook → launchCompany
  → launcher POST /api/companies → schedule worker → provisionCompany
  → {slug}.avril.life#token= (OpenClaw) / dashboard /login (Hermes)
```

**Both fronts are proven end to end.** Lab never calls the RAG (Flujo B is a separate product).

Seats are **ephemeral by design**: the seat, its configuration and its conversation history are
deleted at expiry. There is no retention and no export after that. Persistence is a future SKU.

## Avril Dashboard / Company OS prototype

The Dashboard implements parts of:

- founder onboarding / interview
- opportunity / blueprint / ignition state
- spawn / handoff
- Agent Office
- agent / orchestration data models

It should be classified as a **functional prototype**, not a shipped Company OS.

Its runtime path currently uses an OpenClaw bridge and is not the same deployment path as the Lab.

## LaunchOpenClaw

Core provisioning flow:

request → deployment record → capacity scheduling → Docker provisioning → health check → ready status → Control UI URL

Core provisioning is implemented, but reliability depends on VPS capacity, networking, SSH, Caddy, and operational configuration.

## Brand visual system

**LOCKED** (ADR-004 / `16-brand-visual-system.md`). Shipping `avril.life` is the finished reference for fonts, color, translucent frost glass, CTAs, and chrome patterns. Lab, Systems, Dashboard, and future Avril surfaces inherit the same design system — do not fork.

## Claims we can make today

- Avril has a Lab product surface for renting a hosted agent environment, **two engines: OpenClaw and Hermes**.
- **A complete real-money `pay → ready` flow is verified on both engines** (2 E2E runs, 2026-11-02, zero incidents).
- A Lab seat provisions **one agent** — the product sells what it deploys.
- Avril has a dedicated brand site at `avril.life` (`avril-life-main`) with primary CTA to Lab.
- Avril’s brand visual design system is **LOCKED**; `avril.life` is the finished reference surface (ADR-004).
- Avril has code for Stripe checkout and webhook-triggered launch.
- LaunchOpenClaw and LaunchHermes provision isolated seats on a shared worker fleet.
- Lab seats are **ephemeral by design**: seat, configuration and conversation history are deleted at expiry, stated in the terms.
- Avril has an **encrypted offsite backup** of production state, with a restore exercised by the operator from a machine other than the server.
- Deploys are gated: artifact assertions, one-owner-per-port, public host coverage, and an engine parity gate.
- Avril has a functional Company OS prototype in a separate Dashboard.

## Claims we should not make yet

- a completed commercial Agentic Company OS
- one unified runtime connecting Lab and Dashboard
- production-ready MCP / skills / governance bundles as part of the Lab offer
- a fully secure multi-tenant launcher API
- **persistence or memory retention across plan periods** — not built; not sold
- **concurrency beyond one active seat** — never stress-tested with multiple simultaneous seats
- **Contabo auto-buy in production** — implemented, smoke pending

## Current runtime split

### Lab
`Lab-Avril-Life` → `LaunchOpenClaw` → isolated OpenClaw seat

### Dashboard
`Avril-Dashboard` → OpenClaw bridge / deployer path → Agent Office

These are currently separate runtime paths.

## Current stage

Avril is still in **Stage 1: Deploy an agent**.

Stage 1 is complete only when there is evidence of:

- real payment
- real provisioning
- ready persistent agent
- actual user usage
- repeat usage
- acceptable operational reliability

## Immediate blockers

1. Close production evidence for real `pay → ready`.
2. Address the launcher API authentication gap.
3. Improve fragile Lab persistence / owner-to-agent mapping.
4. Keep Dashboard runtime convergence as an open architecture decision.
5. Do not commercialize Company OS-shaped functionality before Stage 1 evidence exists.
