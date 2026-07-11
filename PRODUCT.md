# Product

## Register

product

## Users

Internal Intake sales / prospecting team (currently a small, hands-on operator
audience). The user sits down with a list of domains or a search criterion and
works through candidate companies one by one: launching analyses, reading the
generated intelligence, judging fit, and lifting the ready-made first message
and follow-ups to start outreach. Their context is focused work inside a local
tool on a desktop — they are mid-task, moving between the leads table, a single
lead's detail, and the AI chat. The interface language is Spanish.

The job to be done: **find the companies worth contacting, understand why
quickly, and leave with something to send.**

## Product Purpose

Intake Lead Sniper finds and prioritizes outbound leads for Intake (a support /
automation product for companies drowning in repetitive user questions). For
each domain it scrapes the live site (with Firecrawl, local scraper, and Common
Crawl as layered fallbacks), detects commercial and support signals, scores the
lead 0–100, and uses a local LLM to generate a pain hypothesis, why-it's-a-good-
lead rationale, recommended contact persona, action plan, first message, and
follow-ups. Everything is reviewable in a local UI and exportable to CSV.

Success looks like: an operator can scan the leads table, trust the score and
the signals behind it, open a high-fit lead, and walk away with a contact and a
message in under a couple of minutes — without second-guessing the data.

## Brand Personality

**Confident, polished, trustworthy.** It should read like a real commercial SaaS
product, not an internal script with a UI bolted on. Refined enough that a
colleague glancing over the operator's shoulder sees a credible tool. The voice
is direct and operator-facing (Spanish), plain and useful over clever. Three
words: **confident, polished, dependable.**

## Anti-references

- **Toy / unserious.** No gradient-everywhere, no emoji-as-UI, no flashy
  hackathon-demo gimmickry. Identity is carried by a disciplined palette,
  typography, and spacing — never by decoration.
- **Cold spreadsheet.** Not a bare data dump of rows and numbers with no
  hierarchy. Scores, signals, and status must be legible at a glance; the table
  guides judgment, it doesn't just store data.
- (Implied house style: avoid the generic Bootstrap-admin default look even
  though Bootstrap 5 is in the stack — the custom CSS is what sets the tone.)

## Design Principles

1. **The tool disappears into the task.** Earned familiarity over novelty.
   Standard affordances (table, filters, sidebar, detail panel) behave exactly
   as a fluent operator expects, so attention stays on the leads.
2. **Score and signal first.** The reason a lead matters — its score and the
   evidence behind it — is the loudest thing on every surface. Everything else
   is supporting context.
3. **Leave with an action.** Every lead view ends in something usable: a
   message, a follow-up, a contact, an export. The UI is judged by whether the
   user leaves with the next step in hand.
4. **Trust through transparency.** Show where data came from (Firecrawl / live
   web / Common Crawl), what's AI-generated vs. extracted, and why a score is
   what it is. The operator should never wonder if the number is invented.
5. **Polished, not decorated.** Refinement comes from rhythm, contrast, and
   consistency — one button vocabulary, one icon style, one color system — not
   from ornament.

## Accessibility & Inclusion

Solid defaults, held honestly: WCAG AA contrast for body and UI text (watch the
muted gray on tinted surfaces), visible focus rings on every interactive
element, full keyboard usability, and a `prefers-reduced-motion` alternative for
every transition. Status colors (score bands, source badges, support maturity)
should stay distinguishable without relying on hue alone. No special assistive-
tech requirements are known for the current internal audience, but the AA floor
is non-negotiable since this is a daily-use tool.
