# Oak & Scroll: design notes

Reference studied: legora.com (home and /customers), fetched 2026-12-09, plus
Framer's customer story on how Legora's team runs its site. We take the
*principles* of editorial confidence from it. We copy no assets, logo, copy,
wording, colours, imagery or layouts. Oak & Scroll is a warm, paper-and-ink
personal-finance brand; the reference is a cool, enterprise legal-AI product.

## What we observed (principles only)

1. **Very short headlines.** The home hero is a single line of about four words
   over a subhead of about six. The statement carries the page; the
   supporting line clarifies it.
2. **One primary action, repeated.** A single primary CTA label appears in the
   header, hero, mid-page and closing band. Secondary actions are quiet text
   links with an arrow glyph.
3. **Proof before explanation.** A "trusted by" strip sits directly under the
   hero. Further down: a study-backed before/after statistic block, security
   certifications as a tidy row of badges, and a founder's vision note.
   On the customers page, three large aggregate figures with short labels sit
   above a filterable grid of named stories.
4. **Modular sections with one idea each.** Platform overview, product cards,
   team/practice tiles, ROI, vision, security, closing CTA. Each section has
   one heading and one job.
5. **Filterable grids** (by type and region) with a "show more" control for
   long lists of proof.
6. **Navigation is flat and short:** six top-level items plus log-in and the CTA;
   mobile collapses to a single "Menu" label. The footer repeats the nav in
   grouped columns, with legal and certification links.
7. **Tone:** concise, benefit-led and confident without exclamation marks.
   Trust and security are stated plainly and early.
8. **Craft is owned in-house.** Per Framer's write-up, Legora's brand team
   directs every page and ships frequent small updates. The implication for
   us: a system of reusable section patterns beats one-off hero art.

## Principles we adopt for Oak & Scroll

### Typography
- **Pairing:** *Instrument Serif* (display, high-contrast, used at large sizes
  and in italic for emphasis) + *Inter Tight* (UI, body, labels, numerals).
- **Scale** (fluid, `clamp()`), ratio about 1.25 at body sizes, opening up to
  about 1.5 at display sizes:
  - Display XL 56 → 128 px, line-height 0.95, tracking -0.02em (hero only)
  - Display L 44 → 80 px (section statements)
  - Display M 32 → 52 px (section headings)
  - H3 22 → 28 px serif; Body 17–18 px / 1.6; Small 14 px; Eyebrow 12 px
    uppercase, +0.12em tracking, sans.
- Numerals in proof and prices use `font-variant-numeric: tabular-nums` so
  counts never jitter.
- Italic serif is the only emphasis device in headlines, and it is rationed: page H1s and the closing
  statements (closing CTA, footer) only. Section H2s and article titles are set in plain roman.

### Whitespace and grid
- 12-column grid, max content width 1320 px, 24–40 px gutters.
- Section padding 96–160 px vertical on desktop, 64–96 px on mobile.
- Hairline rules (`--line`) divide sections the way a ledger divides rows; we
  use rules more than boxes and cards.

### Restraint
- One accent per view. Oak brown is the default accent; Moss marks
  "verified" states; Clay is reserved for the primary CTA hover and alerts.
- No stock photography, gradients or glassmorphism. Visuals are typographic
  or drawn as SVG (ledgers, growth rings).
- Hype adjectives are banned. Every claim is a number or a checkable property.
- No "it's not X, it's Y" sentence shapes anywhere in copy.

### Proof
- A **proof band** directly under the hero holds verifiable facts only (templates with a Start Here sheet,
  one file for both apps, sold on Etsy with buyer protection, zero macros) and a "Built by Joel Augé" byline.
- **Published checks** replace decorative rings in "Our standard": worked-example results recomputed and dated.
- **No invented social proof.** Reviews, ratings and buyer counts appear only when real and linked; the
  markup carries commented REVIEWS SLOTs for that.
- An **"Our standard"** section lists testable commitments as numbered items,
  set like clauses in a document.
- Product pages show the worksheet list (what's inside) before the price.

### Navigation
- Header: wordmark · Templates · Collections · Journal · About · primary
  CTA "Browse the library". Mobile: one "Menu" button opens a full-height
  sheet.
- Footer: four grouped columns plus a closing statement in large serif.

### CTA style
- Primary: solid Ink pill, Paper text, 48 px tall, sans medium. Hover shifts
  to Oak with an arrow that nudges 3 px.
- Secondary: underlined text link with a trailing arrow (→).
- One primary CTA label reused site-wide: "Browse the library". On product pages the primary action is
  "Buy on Etsy — $NN".
- Header lockup: wordmark + thin rule + "PERSONAL FINANCE TOOLS" (letter-spaced, Muted). At 1100px and
  below the descriptor stacks under the wordmark so the header never wraps.

### Motion
- Purposeful and slow (400–900 ms, `cubic-bezier(.2,.7,.2,1)`).
- The hero ledger "fills in" cell by cell once on load; the growth rings
  draw in on scroll; sections rise 12 px and fade on first reveal.
- `prefers-reduced-motion: reduce` disables all of it and shows final states.

### Performance and accessibility
- Static HTML; CSS about 20 KB; JS split per page, deferred.
- Fonts: Google Fonts with `display=swap` and preconnect; system fallbacks are
  size-matched so swap causes minimal shift.
- All media has explicit dimensions or aspect-ratio boxes, so there is no layout shift.
- Colour contrast: Ink on Paper 16.7:1; Oak on Paper 6.8:1; Moss on Paper 6.7:1;
  Clay on Paper 4.9:1 (all pass AA for body text; see assets/brand.md).
- Skip link, visible focus rings (2 px Oak, offset 3 px), landmarks, labelled forms.
