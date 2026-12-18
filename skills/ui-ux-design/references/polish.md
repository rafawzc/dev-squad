# Polish: details that make interfaces feel better

Back to `../SKILL.md`. Small details compound. Apply them after the flow works and is accessible; never at the expense of either.

## Timing

| Interaction | Duration | Easing |
|---|---|---|
| Hover, color, focus change | 100-150 ms | ease-out |
| Press feedback | 80-120 ms | ease-out |
| Small enter (tooltip, dropdown) | 150-200 ms | ease-out |
| Exit | ~150 ms, shorter than enter | ease-in |
| Larger move (drawer, modal) | 200-300 ms | ease-out / custom curve |
| Anything > 400 ms | Rarely; feels slow in repeated use | - |

Delays: show tooltips after ~300-500 ms hover, hide quickly; show a spinner only if loading exceeds ~300 ms, then keep it at least ~500 ms to avoid flicker.

## Micro-interactions

- **Press**: `transform: scale(0.97)` on `:active` for tactile buttons; subtle, and off under reduced motion.
- **Enter**: opacity + small `translateY(4px)` (or scale 0.98) together; avoid big slides.
- **Icon swaps** (copy -> check, play -> pause): cross-fade opacity and scale instead of an instant toggle; keep the swapped state long enough to read (~1.5 s for "Copied").
- **Use transitions for state, keyframes for one-shots**: CSS transitions retarget smoothly when the user changes intent mid-motion; keyframes restart.
- **Never `transition: all`**; list properties. Animate `transform` and `opacity` (compositor-friendly); avoid animating `width`, `height`, `top`, `left`.
- `will-change` only to fix measured first-frame stutter, on `transform`/`opacity`, never `will-change: all`.

```css
.card {
  transition-property: transform, box-shadow;
  transition-duration: var(--duration-fast);
  transition-timing-function: var(--ease-out);
}
.card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
@media (prefers-reduced-motion: reduce) {
  .card, .card:hover { transition: none; transform: none; }
}
```

Vue enter/leave:

```vue
<Transition name="pop"><div v-if="open" class="menu">...</div></Transition>
```

```css
.pop-enter-active { transition: opacity 180ms var(--ease-out), transform 180ms var(--ease-out); }
.pop-leave-active { transition: opacity 120ms ease-in; }
.pop-enter-from { opacity: 0; transform: translateY(4px); }
.pop-leave-to { opacity: 0; }
```

## Layout stability (no shift)

- Reserve space: `width`/`height` or `aspect-ratio` on images, video, embeds and ad slots.
- Skeletons match the final layout's size; swap content in place.
- Fonts: `font-display: swap` plus a size-matched fallback (`size-adjust`) or preload the main face.
- `font-variant-numeric: tabular-nums` for counters, timers, prices and table columns so digits do not jump.
- Buttons that change label ("Save" -> "Saving...") keep a stable width (`min-width` or overlay the spinner).
- Toolbars, tabs and grids keep fixed dimensions when hover, selection or badges appear; use `outline` or inset `box-shadow` for selection instead of changing border width.
- `scrollbar-gutter: stable` on scroll containers that toggle overflow.
- Insert new content below the viewport or with a clear cue; never push content the user is reading or about to click.

## Perceived speed

- Respond instantly (pressed state, optimistic update), finish later.
- Show the shell immediately, stream or progressively render data; prioritize above-the-fold content.
- Prefetch likely next routes or data on hover/intent; lazy-load below-the-fold images (`loading="lazy"`) but not the hero.
- Debounce search input (~200-300 ms) and cancel stale requests so old results never overwrite newer ones.
- Long operations: determinate progress when possible, allow leaving the page, notify on completion.
- Motion must not mask slowness; fix the slowness.

## Visual details

- **Concentric radius**: nested rounded surfaces use `outer = inner + padding`; if padding is large, treat them as separate surfaces.
- **Optical alignment**: icons (play, arrows, asymmetric glyphs) may need a 1-2 px nudge to look centered; prefer fixing the SVG viewBox.
- **Borders vs shadows**: borders for separation and structure, layered subtle shadows for elevation (popovers, dropdowns); avoid both heavy at once.
- **Image edges**: a subtle neutral inset outline (`outline: 1px solid rgb(0 0 0 / 0.1); outline-offset: -1px`, white alpha in dark) keeps images from bleeding into the surface.
- **Text wrapping**: `text-wrap: balance` on headings and short titles, `text-wrap: pretty` on short paragraphs and captions; not on long prose or code. Handle overflow with `overflow-wrap: anywhere` for URLs/IDs and `text-overflow: ellipsis` plus a full-value tooltip/title.
- **Hit areas**: expand small icon buttons to >= 40-44 px with padding or `::before { inset: -8px }`, without overlapping neighbors.
- **Icons**: one icon set, consistent stroke and size (16/20/24), aligned to text baseline; familiar icons for familiar actions, labeled when ambiguous.
- **Scroll**: `overscroll-behavior: contain` on modals and drawers; preserve scroll position on back navigation.
- **Selection and cursor**: `cursor: pointer` only on clickable things; `user-select: none` only on controls, never on content users might copy.

## Review output

Report polish changes as before/after rows; omit principles checked but unchanged:

| Principle | Before | After |
|---|---|---|
| Transition scope | `transition: all 0.3s` | `transition-property: transform, opacity; 150ms` |
| Tabular numbers | Counter width jumps | `font-variant-numeric: tabular-nums` |
| Layout shift | Avatar loads and pushes text | `width`/`height` reserved |

## Checklist

- [ ] Durations 100-300 ms, exits shorter than enters, reduced motion respected
- [ ] No `transition: all` or `will-change: all`; only `transform`/`opacity` animated
- [ ] No layout shift from images, fonts, async content, label changes or selection
- [ ] Spinners delayed and not flickering; skeletons match final layout
- [ ] Dynamic numbers use tabular numerals
- [ ] Nested radii coherent; icons optically centered; consistent icon set
- [ ] Small controls have usable hit areas
- [ ] Stale async results cannot overwrite newer ones
