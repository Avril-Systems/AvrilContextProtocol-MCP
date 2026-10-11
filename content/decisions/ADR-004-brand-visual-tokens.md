# ADR-004 — Brand Visual Tokens (Marketing lock-in)

**Status:** CURRENT  
**Date:** 2026-10-10  
**Amended:** 2026-10-11 (translucent frost optics — Dashboard `glass-nav-modal` numbers)  
**Decision type:** Brand / design system (partial → marketing surfaces)

## Context

While building `avril.life`, glass, intro, CTAs, and chrome were iterated until the hero felt competitive and on-brand. Agents kept inventing variants because only fonts/color/basic glass were locked. A later drift raised frost fill opacity (~58% dark) so panels still read when `backdrop-filter` failed in production — that made marketing glass look like tinted plastic, not the translucent Dashboard modal.

This ADR locks the **visual language for Avril brand surfaces**, with **frost optics** taken from Dashboard’s proven `glass-nav-modal` recipe, expressed through life-main’s `AvrilGlass*` component API.

## Decision

### 1. Fonts (LOCKED)

| Role | Family | CSS / Tailwind |
|---|---|---|
| Body / UI | **Inter** | `--font-sans` / `font-sans` |
| Headings / wordmark / CTAs | **Jura** | `--font-heading` / `font-heading` |
| Accent (rare editorial) | **Playfair Display** | `--font-accent` / `font-accent` |

**Do not** introduce Inter/Roboto/Arial replacements for brand surfaces.  
**Do not** use Matrix fonts on public brand / Lab / Systems marketing unless an explicit Matrix theme mode is on.

### 2. Color (LOCKED)

| Token | Value | Use |
|---|---|---|
| Brand | `#0099af` | Primary interactive / brand accent |
| Brand dim | `#007a8c` | Hover / dim states |
| Brand glow | `rgba(0, 153, 175, 0.6)` | Soft glows only |
| Canvas | `#0a0a0a` | Marketing page background |
| Surface | `oklch(0.14 0 0)` | Raised glass fill base |
| Surface raised | `oklch(0.17 0 0)` | Raised panels |
| Accent lime | `#adfa1e` | **Accent only** (logo hot-zone, cosmic accents) — never primary UI fill |
| Text | near-white / `foreground` | Primary copy on dark |

Semantic Tailwind: `text-brand`, `bg-brand/20`, `border-brand/*` for interactive brand states.

**Do not** treat purple/pink legacy Hub gradients as brand for new work.

### 3. Glass (LOCKED — one frost stack, two components)

**Optical reference:** Dashboard `.glass-nav-modal` (translucent).  
**API reference:** `avril-life-main/components/patterns/avril-glass.tsx` + `.avril-glass-frost`.

| Component | When |
|---|---|
| `<AvrilGlassChrome />` | Floating pills — top bar, thin atmosphere sliders |
| `<AvrilGlassPanel />` | Menus / cards — brand hairline on top by default |

**One frost plate:** `.avril-glass-frost` in `app/globals.css`. Never invent a third frost stack. Legacy class name `.glass-nav-modal` may remain in older apps as an alias of these optics — do not fork a different fill/blur.

**Default frost optics (LOCKED numbers):**

| Property | Value |
|---|---|
| Fill | `rgba(255, 255, 255, 0.06)` |
| Blur / saturate | `blur(24px) saturate(1.5)` |
| Border | `1px solid rgba(255, 255, 255, 0.14)` |
| Inset highlight | `inset 0 1px 0 rgba(255, 255, 255, 0.12)` |
| Prefix order | `-webkit-backdrop-filter` **then** `backdrop-filter` (Lightning CSS / Tailwind v4) |

**Intensity modifiers (marketing — still only two + default):**

| Class | When | Optics |
|---|---|---|
| *(default frost)* | Menus / panels / strong chrome | Numbers above |
| `.avril-glass-chrome--whisper` / `.avril-glass-panel--whisper` | Sliders only | Fill ~`rgba(255,255,255,0.03)`; blur ≥ `20px` |
| `.avril-glass-chrome--whisper-nav` | Top bar only (+ optional `showBrandLine`) | Fill ~`rgba(255,255,255,0.08)`; same blur family; still translucent — not dark sludge |

**Hard rules:**

- Never put `opacity < 1`, `transform`, or `isolation: isolate` on glass nodes or ancestors — kills `backdrop-filter`. Hide with `visibility`, not opacity.
- Frost is a separate layer from content (Safari-safe).
- **Do not raise fill alpha to “fix” missing blur.** If blur disappears in prod, fix CSS shipping (keep both `-webkit-` and unprefixed `backdrop-filter`).

### 4. Buttons (LOCKED — marketing)

| Role | Component | Notes |
|---|---|---|
| Primary / “magic” CTA | `<CosmicButton />` | Thin border (`p-px`), slow spin (`14s`), soft hover (`inset-[-1px]`), `duration-500` |
| Secondary / brand metal | `<MarketingBrandButton />` → `LiquidMetalButton` | `motion="calm"` on marketing hero |

Do not invent a third CTA chrome for brand marketing without amending this ADR.

### 5. Marketing composition — hero reference (LOCKED)

Living reference: **`avril.life` hero** (`avril-life-main` marketing components).

| Element | Spec |
|---|---|
| Atmosphere | Full-bleed Clipflow ASCII + soft liquid-metal rings behind copy |
| Top bar | Centered flat chrome; **entire pill toggles menu**; logo decorative (not home link); menu icon = short rule + chevron |
| Menu icon hover | Line and chevron separate by **1px** only (`group/nav`) |
| Title entrance | Contour reveal — brand stroke → white fill iris (`avril-contour-reveal`) after intro |
| CTAs | Stacked vertically, below the rings, `gap-6` |
| Atmosphere sliders | Fixed bottom; whisper glass; **no track line**; `<>` brand glyph thumbs |

Intro cinematic (`CinematicScene` → heatmap handoff → top bar) is part of the brand landing language — do not replace with a generic fade-in landing without an ADR.

### 6. Code sources of truth

| Surface | Path |
|---|---|
| TS tokens | `avril-life-main/lib/avril-tokens.ts` |
| CSS tokens / glass / hero motion | `avril-life-main/app/globals.css` |
| Glass components | `avril-life-main/components/patterns/avril-glass.tsx` |
| Hero / nav / CTAs | `avril-life-main/components/marketing/*` |
| Living doc | `16-brand-visual-system.md` |
| Agent rule | `avril-life-main/.cursor/rules/brand-visual-lock.mdc` |

## Consequences

- Propagate this language to Lab / Systems / new Avril pages before inventing alternatives.
- Agents must not invent a fifth glass, a third CTA style, or a different top-bar pattern for brand marketing.
- After docs change, reindex the Avril knowledge MCP.

## Non-decision

Still open: full type/spacing scale, light mode, Dashboard office density, `avril.systems` long-form layout nuances, iconography pack beyond the menu chevron.
