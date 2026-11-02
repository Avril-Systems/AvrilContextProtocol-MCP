# Current Product — Avril Agent Launcher

**Status:** CURRENT / WIP  
**Scope:** Product  
**Last updated:** 2026-10-10

## Product role

The Agent Launcher is Avril's current commercial wedge into the agentic economy.

Public hostname: **`lab.avril.life`** (legacy `agentes.avril.life` redirects here). Brand hub is separate: **`avril.life`** (`avril-life-main`).

## Core job

> Deploy a persistent AI agent without requiring the user to manually operate the underlying server infrastructure.

## Current code reality

### `Lab-Avril-Life` (formerly `Avril-Agentes-Landing`)

Owns Lab product marketing, rental flow, Stripe checkout, Stripe webhook, rental status, and user-facing access to provisioned agents. Not the apex brand site.

### `LaunchOpenClaw`

Owns deployment requests, capacity scheduling, Docker provisioning, health checks, OpenClaw seat lifecycle, and Control UI URL generation.

## Current end-to-end flow

landing → wallet/sign-in where required → `/renta` → Stripe checkout → Stripe webhook → LaunchOpenClaw → Dockerized OpenClaw seat → health check → ready status → Control UI

This path is **implemented in code**.

Production proof that a real payment reliably results in a ready agent is **VERIFIED** as of
2026-11-02: two complete end-to-end runs (OpenClaw and Hermes) closed with zero incidents, peak
memory at 45 % of the container limit. See `current-state/CURRENT-STATE.md`.

## Current implementation status

### BUILT

- Lab marketing / rental surface
- Stripe checkout code path
- Stripe webhook launch path
- hosted OpenClaw provisioning
- deployment status API
- Control UI URL pattern

### WIP

- owner-to-agent persistence across hosts
- operational reliability under capacity / VPS failure (concurrency never stress-tested)
- BYOK as a polished provisioning experience
- **resolved 2026-11-02:** verified production `pay → ready` on **both** engines
  (OpenClaw and Hermes, two full E2E runs, zero incidents)

### MOCK / NOT SHIPPED

- developer sandbox API
- broader template / Connected phase
- some fallback checkout paths

## Commercial boundary

The simplest current offer remains:

> Avril deploys and hosts the persistent agent runtime.

Avril does not need to guarantee the business outcome produced by the agent in the first version.

## Main risk

A pure hosted-OpenClaw offer can commoditize. Durable value may move upward into configuration, context, tools, permissions, skills, templates, governance, and multi-agent operations.

Those should be learned from usage rather than prebuilt as assumptions.
