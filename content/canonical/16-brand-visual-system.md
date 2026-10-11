# Brand Visual System

**Status:** CURRENT — fonts, color, glass, marketing chrome/CTAs/hero language LOCKED  
**Authority:** founder-decision + `ADR-004`  
**Audience:** internal · technical · agents  
**Last verified:** 2026-10-11  
**Reference surface:** `avril.life` hero composition + Dashboard translucent frost optics  
**Surfaces:** `avril.life`, Lab, Dashboard, Systems (same family)

## Purpose

Stop visual drift. Propagate dark canvas, brand teal, **translucent glass** (Dashboard `glass-nav-modal` numbers via `AvrilGlass*`), Cosmic + LiquidMetal CTAs, and cinematic atmosphere — instead of reinventing per page.

See also: `decisions/ADR-004-brand-visual-tokens.md`.

---

## Fonts — LOCKED

| Role | Font | Notes |
|---|---|---|
| Body / UI | Inter | Default `font-sans` |
| Headings / nav / CTAs | Jura | `font-heading` — brand signal |
| Editorial accent | Playfair Display | Rare; not default UI |

Jura must remain visible on marketing headings. Avoid Inter-only “AI SaaS” pages.

---

## Color — LOCKED

| Name | Hex / value | Token |
|---|---|---|
| Brand teal | `#0099af` | `--avril-brand` / `avrilColors.brand` |
| Brand dim | `#007a8c` | `--avril-brand-dim` |
| Canvas | `#0a0a0a` | `--avril-canvas` |
| Lime accent | `#adfa1e` | accents only (never primary UI fill) |
| Surface | `oklch(0.14 0 0)` | `--surface` |

Interactive: idle muted → hover/active `bg-brand/20` + `text-brand`.

Do not extend purple/pink Hub gradients for new brand UI.

---

## Glass — LOCKED

### Components (required)

1. `<AvrilGlassChrome />` — pills / top bar / slider shells  
2. `<AvrilGlassPanel />` — menus / cards (+ brand hairline)

One frost: `.avril-glass-frost`. Separate frost layer from content.  
Optical source: Dashboard `.glass-nav-modal` (not the denser office `.glass` / `.glass-strong`).

### Default frost optics

| Property | Value |
|---|---|
| Fill | `rgba(255, 255, 255, 0.06)` |
| Blur / saturate | `blur(24px) saturate(1.5)` |
| Border | `1px solid rgba(255, 255, 255, 0.14)` |
| Inset | `inset 0 1px 0 rgba(255, 255, 255, 0.12)` |

`-webkit-backdrop-filter` before `backdrop-filter` (prod minify).

### Intensity

| Modifier | Use |
|---|---|
| *(default)* | Menus / panels |
| `--whisper` | Sliders only — thinner fill, blur ≥ 20px |
| `--whisper-nav` | Top bar — slightly more contour; `showBrandLine` |

### Hard constraints

- No `opacity` / `transform` / `isolation` on glass or ancestors  
- Hide with `visibility`, not opacity  
- Do not invent a third frost stack  
- Do not raise fill alpha to compensate for missing blur — fix blur shipping instead 

---

## Buttons — LOCKED (marketing)

| Role | Component |
|---|---|
| Primary CTA | `CosmicButton` — thin border, 14s spin, soft hover |
| Secondary CTA | `MarketingBrandButton` / `LiquidMetalButton` (`motion="calm"`) |

---

## Hero / marketing chrome — LOCKED (reference: avril.life)

- Full-bleed ASCII atmosphere + soft metal rings behind copy  
- Centered top bar; **whole chrome opens menu**; logo not a separate home link  
- Menu icon: short rule + chevron; hover separates by **1px**  
- Title: contour reveal (brand stroke → white iris fill) after intro  
- CTAs stacked under the rings  
- Bottom atmosphere sliders: whisper glass, no track, `<>` thumbs  

Do not replace this language with a generic card/dashboard hero on brand landings.

---

## Still OPEN

- Full type / spacing scale  
- Light mode  
- Dashboard office density specifics  
- Broader iconography pack  
- Long-form `avril.systems` page templates (may reuse chrome/CTAs above)

---

## Implementation map

| Repo | Where |
|---|---|
| `avril-life-main` | `lib/avril-tokens.ts`, `app/globals.css`, `components/patterns/avril-glass.tsx`, `components/marketing/*` |
| `Docs/avril-docs-v0.2` | This file + `ADR-004` |
| Knowledge MCP | Reindex after publish |

## Agent rule

Read ADR-004 first. Prefer existing tokens and marketing components. Do not invent a new glass, CTA, or top-bar pattern for Avril brand surfaces.
