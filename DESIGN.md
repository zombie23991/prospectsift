---
name: Intake Lead Sniper
description: A confident, polished operator's desk for finding, scoring, and acting on outbound leads.
colors:
  brand: "#3b5bff"
  brand-deep: "#2f4ce0"
  brand-bg: "#eef1ff"
  brand-soft: "#f3f5ff"
  bg: "#f6f7f9"
  surface: "#ffffff"
  line: "#e8eaed"
  line-strong: "#d8dbe0"
  soft: "#f1f3f5"
  surface-2: "#fcfcfd"
  text: "#1a1d23"
  ink-2: "#3f4451"
  ink-3: "#54585f"
  muted: "#646b78"
  faint: "#c2c6cd"
  green: "#0f766e"
  green-bg: "#e6f5f1"
  blue: "#2563eb"
  blue-bg: "#eaf1ff"
  amber: "#9a6700"
  amber-bg: "#fff5d9"
  red: "#b42318"
  red-deep: "#9a1d14"
  red-bg: "#fdeceb"
typography:
  page-title:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "24px"
    fontWeight: 750
    lineHeight: 1.2
    letterSpacing: "normal"
  stat:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "normal"
  section:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "normal"
  body:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "normal"
  label:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "0.04em"
  mono:
    fontFamily: "ui-monospace, Menlo, Consolas, monospace"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "normal"
rounded:
  sm: "7px"
  md: "8px"
  lg: "12px"
  pill: "999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "14px"
  lg: "18px"
  xl: "26px"
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.brand-deep}"
    textColor: "{colors.surface}"
  button-ghost:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
    height: "36px"
  button-danger:
    backgroundColor: "{colors.red}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "0 10px"
    height: "38px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: "18px"
  badge-score:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    padding: "4px 9px"
  nav-item-active:
    backgroundColor: "{colors.brand-bg}"
    textColor: "{colors.brand}"
    rounded: "{rounded.md}"
    padding: "9px 10px"
---

# Design System: Intake Lead Sniper

## 1. Overview

**Creative North Star: "The Sales Desk"**

This is a polished workspace for working leads, not an internal script with a UI
bolted on. The operator sits down at a desk that already knows the job: a quiet
indigo-on-near-white surface, a persistent left rail for navigation, and a
content area that is score-first and ends in something to send. The system reads
like a real commercial SaaS product — credible enough that a colleague glancing
over a shoulder trusts it instantly — while staying dense and fast where the work
actually happens (the leads table, the lead detail, the AI chat).

The character is **tactile and confident**: surfaces are flat at rest but
respond crisply to touch. Rows tint indigo on hover, inputs bloom a soft focus
ring, the active nav item lifts into a brand-tinted pill. Color is disciplined —
a single indigo accent (`#3b5bff`) carries every actionable thing, and a small,
fixed semantic vocabulary (teal, blue, amber, red) carries score bands, support
maturity, and run status. Identity comes from rhythm, contrast, and consistency,
never from ornament.

This system explicitly rejects two things named in PRODUCT.md. It is **not a
toy**: no gradient fills, no emoji-as-UI, no flashy hackathon-demo gimmickry. And
it is **not a cold spreadsheet**: scores, signals, and status are legible at a
glance and the table guides judgment rather than just storing rows. It also keeps
clear of the generic Bootstrap-admin default look, even though Bootstrap 5 is in
the stack — the custom CSS sets the tone.

**Key Characteristics:**
- Cool near-white canvas (`#f6f7f9`) with crisp white surfaces and hairline borders.
- One indigo accent for everything actionable; semantic colors only for state.
- Inter throughout, weight-driven hierarchy, no display/body pairing.
- Flat at rest, expressive on interaction — hover tints, focus rings, pill states.
- Density where it earns it: sticky table headers, a spreadsheet view, a sticky filter rail.

## 2. Colors

A cool, restrained palette: near-white neutrals carrying a single saturated indigo accent, plus a fixed four-color semantic set reserved strictly for state.

### Primary
- **Sniper Indigo** (`#3b5bff`): The one voice of the interface. Used for the primary button, active nav, current selection, focus borders, links, score-bar fills, timeline dots, and every hover-reveal of an actionable element. If something is clickable-and-primary, it is this indigo; nothing decorative ever is.
- **Indigo Deep** (`#2f4ce0`): The pressed/hover state of the primary button only. A single step darker for tactile feedback.
- **Indigo Wash** (`#eef1ff`): The brand tint behind the active nav pill, focus rings, and selection bars. Quiet enough to sit under text.
- **Indigo Mist** (`#f3f5ff`): The barely-there row-hover and mini-row-hover tint. The lightest signal that a row is live.

### Neutral
- **Desk Canvas** (`#f6f7f9`): The app body background. Cool, not warm — this is a tool, not a magazine.
- **Surface White** (`#ffffff`): Cards, the sidebar, table bodies, inputs. The working paper on the desk.
- **Hairline** (`#e8eaed`) / **Hairline Strong** (`#d8dbe0`): Dividers and borders. Strong is for input strokes and chip outlines; plain for table rows, card edges, and section rules.
- **Soft Fill** (`#f1f3f5`): Resting fill for inert pills, neutral badges, score chips, progress tracks, and icon tiles.
- **Surface-2** (`#fcfcfd`): A barely-there off-white for secondary surfaces — table zebra striping, the filter chip-bar, message blocks. One step quieter than pure white.

The text ramp runs ink → faint, each tier AA-safe on light surfaces except the last (decorative only):
- **Ink** (`#1a1d23`): Primary text. Near-black, never pure black.
- **Ink-2** (`#3f4451`): Body prose and nav-item labels — full-strength reading text a hair softer than Ink.
- **Ink-3** (`#54585f`): Tertiary text — chip labels, timeline detail, score-bar captions, field summaries (~7:1 on white).
- **Muted** (`#646b78`): Secondary text, labels (table headers, nav groups), captions, and placeholder text — all share this one AA-safe gray (≈5:1 on the canvas, 5.4:1 on white). **Hold the line at AA here — never lighten muted text further on tinted fills.**
- **Faint** (`#c2c6cd`): **Decorative only** — the row chevron and empty-state glyph. Never used for text that must be read.

### Semantic (state only)
- **Sniper Teal** (`#0f766e` on `#e6f5f1`): The top score band ("sniper"), low support maturity, and the AI-done / source-on state.
- **Strong Blue** (`#2563eb` on `#eaf1ff`): The "strong" score band, running / pending / info states.
- **Review Amber** (`#9a6700` on `#fff5d9`): The "review" score band, medium support maturity, and warning notices.
- **Alert Red** (`#b42318` on `#fdeceb`, hover `#9a1d14`): Low score band, high support maturity, destructive actions, and error states.

### Named Rules
**The One Voice Rule.** Indigo means "actionable." It is never used to decorate, fill space, or add flavor. If a screen has indigo where nothing is clickable, that indigo is wrong.

**The State-Only Color Rule.** Teal, blue, amber, and red appear *only* to communicate score band, support maturity, run status, or destructive intent. They never style a heading, a card, or a layout for visual interest.

## 3. Typography

**Body & Display Font:** Inter (with `ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif`)
**Mono Font:** `ui-monospace, Menlo, Consolas, monospace` — for source pills, the domain-list textarea, and any raw identifier.

**Character:** One family, tuned by weight. Inter carries everything from the 24px page title down to the 11px nav group label; hierarchy comes from weight (400–800) and size on a tight scale, not from a second typeface. This is deliberate product discipline — a display face here would read as costume.

### Hierarchy
- **Page Title / h1** (750, 24px, 1.2): One per page, top-left. The screen's name.
- **Stat Number** (800, 26px): Dashboard metrics; the loudest numerals in the system.
- **Score Chip** (800, 20px): The lead's headline score on the detail page.
- **Section / h2** (700, 14px, with a 16px muted icon): Card and panel headings. Same size as body — weight and the icon do the separating.
- **Body** (400, 14px, 1.55): Default reading text; muted-ink prose. Cap prose blocks at 65–75ch; data and table cells may run denser.
- **Label / Table Head** (700, 12px, uppercase, +0.04em tracking, muted): Column headers and field labels. The nav group label runs smaller (11px, +0.06em).
- **Mono** (400, 13px, 1.5): Source pills (11px), the domain textarea, raw URLs.

### Named Rules
**The One-Family Rule.** Inter does all the work. Never introduce a second font family for "personality" — personality here is weight, spacing, and color discipline.

**The Weight-Ladder Rule.** Emphasis steps through weight (550 → 650 → 700 → 750 → 800), not through size jumps or color. Most hierarchy in dense UI is a weight change at the same size.

## 4. Elevation

The system is **flat by default with a single ambient lift**. Surfaces (cards, the table, filters, stats, run progress) sit on the canvas with a 1px hairline border and one whisper-soft shadow; depth is carried mostly by the border and the canvas/surface contrast, not by heavy shadowing. This keeps the desk calm and avoids the "2014 app" look of dark, tight drop shadows.

### Shadow Vocabulary
- **Ambient Card** (`box-shadow: 0 1px 2px rgba(16,24,40,0.04), 0 1px 3px rgba(16,24,40,0.06)`): The only resting shadow. Lifts cards, the table, filter rail, stat tiles, the search hero, and the mode-tab active state just off the canvas.
- **Focus Ring** (`outline: 3px solid #eef1ff; border-color: #3b5bff`, or `box-shadow: 0 0 0 3px #eef1ff`): The interactive depth cue. Inputs, textareas, and the search hero bloom this indigo wash on focus — a tactile "you're here" without motion.

### Named Rules
**The Flat-By-Default Rule.** Surfaces are flat at rest. The only shadow is the single ambient card lift; the only other depth is the focus ring, which appears as a *response to state*. If you reach for a second, darker shadow to make something "pop," reconsider the layout instead.

## 5. Components

### Buttons
- **Shape:** Gently rounded (8px / `rounded.md`), min-height 36px, 8px×14px padding, 650 weight, with a 16px leading Lucide icon.
- **Primary:** Solid Sniper Indigo (`#3b5bff`) fill, white text, matching border. Hover deepens to Indigo Deep (`#2f4ce0`). This is the page's main action (Analizar, Aplicar filtros).
- **Ghost:** White surface, ink text, Hairline Strong border. Hover fills Soft (`#f1f3f5`). The secondary action (Exportar, Cancelar).
- **Danger:** Solid Alert Red fill, white text; hover `#9a1d14`. Plus a **danger-ghost** variant (red text, red-tinted border, red-bg hover) for less-committal destructive actions.
- **Tiny:** 26px min-height, 12px text, 14px icon — for inline toolbar actions (select bar).
- **Disabled:** `opacity: 0.55; cursor: not-allowed` globally.

### Chips & Pills
- **Filter chip:** Pill (999px), Hairline Strong border, white surface, 12px text, with a trailing 14px × icon to remove. Hover flips border and text to indigo.
- **Suggestion chip:** Pill, Soft fill, 1px Hairline border. Hover fills Indigo Wash with indigo text. Used in the query builder.
- **Pill (generic):** Pill, Soft fill, muted text — inert metadata (segment, channel). The **source-pill** is the mono variant.
- **Score badge:** Squarer (7px radius), 800 weight, min-width 38px. Default Soft/muted; recolors by band — `badge-sniper` (teal), `badge-strong` (blue), `badge-review` (amber), `badge-low` (soft).
- **Maturity / status pills:** Same semantic mapping — `maturity-baja`/`src-on` teal, `maturity-media` amber, `maturity-alta` red.

### Cards / Containers
- **Corner style:** 12px (`rounded.lg`).
- **Background:** Surface White on Desk Canvas.
- **Shadow:** Ambient Card only (see Elevation).
- **Border:** 1px Hairline.
- **Internal padding:** 18px. `.alert` recolors to red-tinted; `.card + .card` stacks with 14px gap. **Never nest a card inside a card.**

### Inputs / Fields
- **Style:** 38px tall, 8px radius, white surface, Hairline Strong stroke, `font: inherit`.
- **Focus:** 3px Indigo Wash outline + indigo border (the focus ring from Elevation). The search hero uses a `0 0 0 3px` ring on `:focus-within`.
- **Textareas:** `.domain-box` is mono, min 300px, vertical-resize only; `.chat-box` inherits Inter.

### Navigation
- **Style:** Sticky 248px left sidebar (collapses to 72px icon-rail via a toggle, persisted in `localStorage`; reflows to a horizontal top bar under 720px). Brand mark is a 30px indigo rounded square ("IS").
- **Nav items:** 8px radius, 550 weight, muted ink. Hover fills Soft. **Active** fills Indigo Wash with indigo text at 700 weight.
- **Group labels:** 11px uppercase, +0.06em tracking, light gray — hidden when collapsed.

### Signature: The Leads Table
The product's center of gravity. Sticky uppercase column headers (12px/700/muted) over a white body with hairline rows. Rows are `cursor: pointer` and tint Indigo Mist on hover, which also turns the trailing chevron (`.col-go`) indigo — the whole row reads as one affordance. A denser **`.sheet`** spreadsheet variant adds zebra striping (`#fcfcfd`), right borders, sortable headers with ▲/▼ indicators, and a horizontal scroll. The score column leads; the company cell pairs a 20px favicon with a 2-line-clamped name and muted domain.

### Signature: The Lead Detail Grid
Three columns (280px fields / fluid content / 320px sticky AI chat) collapsing responsively. Carries the score chip + metric badges, tabbed AI output, a vertical **action-plan timeline** (indigo dots on a hairline spine, `tl-when` indigo pill), copyable message blocks, and indigo score bars. The chat shows indigo user bubbles (right) against Soft bot bubbles (left).

## 6. Do's and Don'ts

### Do:
- **Do** keep Sniper Indigo (`#3b5bff`) as the single accent for everything actionable — primary buttons, active nav, links, selection, focus, score fills. One voice.
- **Do** reserve teal / blue / amber / red strictly for state: score band, support maturity, run status, destructive intent.
- **Do** build hierarchy from Inter weights (550–800) at a tight size scale, not from a second font or large size jumps.
- **Do** keep surfaces flat with the single Ambient Card shadow; let the focus ring be the interactive depth cue.
- **Do** make whole rows the affordance — hover tint plus the chevron recolor, so the click target reads as one thing.
- **Do** hold muted text (`#6b7280`) at AA contrast on its background; if it sits on a tinted fill and the contrast is close, step it toward Ink, never lighter.
- **Do** pair every interactive component with visible hover, focus, active, and disabled states — and give every transition a `prefers-reduced-motion` fallback.

### Don't:
- **Don't** make it a **toy**: no gradient fills, no `background-clip: text` gradient text, no emoji-as-UI, no flashy hackathon-demo gimmickry. (PRODUCT.md anti-reference.)
- **Don't** make it a **cold spreadsheet**: never ship bare rows and numbers with no hierarchy — scores, signals, and status must be legible at a glance and guide judgment.
- **Don't** drift into the **generic Bootstrap-admin** look — stock cards, default blues, AdminLTE chrome. The custom CSS sets the tone.
- **Don't** use indigo decoratively. If indigo appears where nothing is clickable, it's wrong (The One Voice Rule).
- **Don't** add a second, darker shadow to make something "pop" — fix the layout or use the border/canvas contrast instead.
- **Don't** use `border-left`/`border-right` greater than 1px as a colored accent stripe on cards, list items, or alerts — use full borders or background tints (e.g. `.alert`, `.run-item-error`).
- **Don't** introduce a display or novelty font in labels, buttons, or data. Inter only.
- **Don't** nest cards inside cards.
