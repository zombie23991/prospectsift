# Design System

## Theme

ProspectSift uses a restrained, neutral product interface. Dense tables and
settings surfaces should feel precise and quiet. Violet marks primary actions
and active navigation. Green is reserved for successful states, connected
providers, and high scores. Blue is reserved for links and secondary information.

## Color

All interface colors come from `src/prospectsift/web/static/css/tokens.css`. The
light theme uses near-neutral backgrounds and surfaces, soft one-pixel dividers,
dark neutral text, and separate semantic ramps for primary, info, warning, and
danger states. Never place large green or blue fills behind application content.

## Typography

Use the platform-installed SF Pro family first, followed by Inter, Segoe UI,
and the system sans-serif. Proprietary font binaries are not embedded or
redistributed. Product headings use a fixed compact scale. Labels and data use
tabular numerals where alignment helps. Letter spacing remains zero.

## Layout

Desktop uses a 240px sticky sidebar, a 48px topbar, full-width data surfaces,
and an optional 380px contextual detail panel. Settings content is constrained
to 780px. Below 880px, the sidebar becomes a modal drawer and tables become
stacked record rows without page-level horizontal scrolling.

## Components

Controls use 4-8px radii, one-pixel borders, minimal elevation, 32-36px visual
heights on desktop, and 44px touch targets for coarse pointers. Reusable Jinja
macros define buttons, badges, inputs, toggles, empty states, provider rows, and
table shells. Every interactive component has hover, focus-visible, active,
disabled, loading, error, and success treatment where applicable.

## Motion

Motion only communicates state. Drawer, modal, toast, and loading transitions
use 150-200ms ease-out timing and become instant under reduced-motion settings.

## Accessibility

Target WCAG 2.2 AA. Keep visible focus, semantic landmarks and labels, keyboard
navigation, ARIA live regions, non-color-only statuses, Escape-close dialogs,
and 200% zoom support.
