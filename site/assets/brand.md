# Oak & Scroll brand kit

## Name
**Oak** stands for durable, slow-growing wealth and the craft of making things that last.
**Scroll** stands for the ledger: record-keeping, the written plan.
The ampersand joins them and serves as the monogram.

## Marks
| File | Use |
|---|---|
| `logo.svg` | Primary lockup, Ink with Oak ampersand, on light backgrounds |
| `logo-paper.svg` | Lockup for dark backgrounds (Paper with light-oak ampersand) |
| `logo-inline.svg` | `currentColor` source for inlining in HTML; ampersand reads `var(--amp)` |
| `mark.svg` / `mark-paper.svg` | Monogram: italic ampersand inside three eccentric growth rings |
| `favicon.svg` | Monogram in Paper on an Ink rounded square |
| `img/apple-touch-icon.png`, `img/og.png` | Raster exports (rendered by `scripts/render_raster.py`) |

The rings are drawn off-centre on purpose, the way heartwood sits in a real oak
cross-section. Keep at least 0.25 x the mark's height as clear space. Minimum
size: 16 px for the mark, 96 px wide for the lockup.

Glyphs are Instrument Serif (SIL Open Font License 1.1) converted to outlines by
`scripts/build_brand.py`, so the SVGs need no installed font.

## Palette
| Token | Hex | Role | Contrast on Paper |
|---|---|---|---|
| Ink | `#14130F` | Text, primary buttons, dark bands | 16.7:1 |
| Paper | `#F6F2EA` | Page background | |
| Paper-2 | `#EDE7DA` | Alternate band / shaded input cells (refinement) | |
| Oak | `#6B4E2E` | Accent, links, focus ring | 6.8:1 |
| Oak-light | `#C9A57A` | Accent on Ink only | 8.1:1 on Ink |
| Moss | `#3F5B45` | "Verified" / positive states | 6.7:1 |
| Clay | `#A8502F` | Alerts and CTA hover only, used sparingly | 4.9:1 |
| Muted | `#5E584D` | Secondary text (refinement) | 6.3:1 |
| Line | `#DCD5C7` | Hairline rules and borders (decorative only) | |

## Type
- Display: **Instrument Serif** 400 and italic. Use italic as the only emphasis in headlines.
- UI and body: **Inter Tight** 400/500/600. Tabular numerals for all figures.

## Voice
Calm, precise and concrete. Prefer numbers and checkable properties
("12 worksheets", "no macros", "opens in Excel and Google Sheets") over
adjectives. Never use "It's not X, it's Y" constructions or variants; state the
positive claim directly.
