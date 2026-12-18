# Accessibility: WCAG 2.2 AA checklist and testing

Back to `../SKILL.md`. Principles: Perceivable, Operable, Understandable, Robust (POUR). Native HTML first; ARIA only to fill gaps.

## Checklist by principle

### Perceivable
- [ ] 1.1.1 Non-text content: meaningful images have `alt`; decorative ones `alt=""`; icon-only controls have a name
- [ ] 1.3.1 Info and relationships: headings, lists, tables, labels and landmarks in markup, not just visuals
- [ ] 1.3.5 Input purpose: `autocomplete` on personal-data fields
- [ ] 1.4.1 Use of color: color is never the only signal (add icon, text, underline)
- [ ] 1.4.3 Contrast: 4.5:1 text, 3:1 large text (>= 24 px or 19 px bold)
- [ ] 1.4.4 / 1.4.10 Resize and reflow: 200% text, 320 px width / 400% zoom without loss or 2D scrolling
- [ ] 1.4.11 Non-text contrast: inputs, buttons, icons, focus rings 3:1
- [ ] 1.4.12 Text spacing: survives increased line/letter/word spacing (no fixed heights)
- [ ] 1.4.13 Hover/focus content: tooltips dismissible (Escape), hoverable, persistent

### Operable
- [ ] 2.1.1 / 2.1.2 Keyboard: everything operable; no keyboard trap
- [ ] 2.4.1 Bypass blocks: skip link to `<main>`
- [ ] 2.4.2 Page titled: `document.title` updated on route change
- [ ] 2.4.3 Focus order: follows reading order; no positive `tabindex`
- [ ] 2.4.4 Link purpose: understandable from text (or context)
- [ ] 2.4.6 Headings and labels describe topic or purpose
- [ ] 2.4.7 Focus visible; 2.4.11 focus not obscured by sticky headers, banners, toasts
- [ ] 2.5.3 Label in name: accessible name contains the visible text
- [ ] 2.5.7 Dragging: single-pointer alternative (buttons, menus)
- [ ] 2.5.8 Target size: >= 24x24 CSS px or enough spacing
- [ ] 2.2.1 / 2.2.2 Timing: time limits adjustable; moving/auto-updating content can pause

### Understandable
- [ ] 3.1.1 Language: `<html lang>` set; `lang` on foreign-language passages
- [ ] 3.2.1 / 3.2.2 No change of context on focus or on input alone (no auto-submit on select)
- [ ] 3.2.6 Consistent help: help link/contact in the same place across pages
- [ ] 3.3.1 / 3.3.3 Errors identified in text, with a suggestion to fix
- [ ] 3.3.2 Labels or instructions for inputs (format hints before the field)
- [ ] 3.3.7 Redundant entry: do not ask for the same info twice in one flow
- [ ] 3.3.8 Accessible authentication: allow paste and password managers; no cognitive puzzles

### Robust
- [ ] 4.1.2 Name, role, value exposed for every custom control
- [ ] 4.1.3 Status messages announced via live regions without moving focus

## Patterns (Vue 3 + HTML)

Icon button:

```vue
<button type="button" aria-label="Delete invoice" @click="remove">
  <TrashIcon aria-hidden="true" />
</button>
```

Field with hint and error:

```vue
<label :for="id">Phone</label>
<p :id="`${id}-hint`" class="hint">Include country code, e.g. +55 11 91234-5678</p>
<input :id="id" type="tel" autocomplete="tel" :aria-invalid="!!error"
  :aria-describedby="[`${id}-hint`, error && `${id}-err`].filter(Boolean).join(' ')" />
<p v-if="error" :id="`${id}-err`">{{ error }}</p>
```

Disclosure (accordion):

```vue
<button type="button" :aria-expanded="open" :aria-controls="panelId" @click="open = !open">
  Shipping details
</button>
<div :id="panelId" :hidden="!open">...</div>
```

Status region (render it always; change only its text):

```vue
<p role="status" class="sr-only">{{ statusMessage }}</p>
```

Modal with native `<dialog>` (focus containment and Escape are built in; restore focus yourself):

```vue
<script setup lang="ts">
import { useTemplateRef } from "vue";
const dialog = useTemplateRef<HTMLDialogElement>("dialog");
let opener: HTMLElement | null = null;
function open() { opener = document.activeElement as HTMLElement; dialog.value?.showModal(); }
function close() { dialog.value?.close(); } // @close restores focus
</script>

<template>
  <dialog ref="dialog" aria-labelledby="dlg-title" @close="opener?.focus()">
    <h2 id="dlg-title">Delete project?</h2>
    <p>This removes 12 files and cannot be undone.</p>
    <button type="button" @click="close">Cancel</button>
    <button type="button" class="danger">Delete project</button>
  </dialog>
</template>
```

Visually hidden utility:

```css
.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0;
}
```

For composite widgets (tabs, menu, combobox, listbox, grid, tree) follow the WAI-ARIA Authoring Practices keyboard model exactly (arrow keys inside, Tab to leave, roving `tabindex` or `aria-activedescendant`), or use a vetted headless library. A half-implemented role is worse than a plain button.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `<div @click>` / `<span @click>` | `<button type="button">` or `<a href>` |
| `role="button"` without `tabindex="0"` and Enter/Space | Use `<button>` |
| Placeholder as label | Visible `<label>`; placeholder only as example |
| `outline: none` with no replacement | `:focus-visible` ring, 3:1 contrast |
| `aria-hidden="true"` on focusable content | Remove from tab order or do not hide |
| `aria-label` on a `div` without role | Use a landmark or heading with `aria-labelledby` |
| Red border as the only error signal | Error text + icon + `aria-invalid` |
| Live region inserted with its message | Keep region mounted, update text |
| "Click here", "Read more" | Describe destination |
| Autoplaying media, carousels without pause | Pause control, no autoplay with sound |

## How to test

1. **Keyboard pass** (every UI change): unplug the mouse. Tab through the flow; check visible focus, logical order, nothing unreachable, no traps, Escape closes overlays, focus returns to the trigger, Enter/Space activate.
2. **Automated scan** with axe in Playwright (catches roughly a third of issues; never the only check):

```ts
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("checkout has no detectable a11y violations", async ({ page }) => {
  await page.goto("/checkout");
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(results.violations).toEqual([]);
});
```

   Scan each meaningful state (open dialog, error shown), not only the initial page. Use role-based locators (`getByRole`, `getByLabel`) so tests also exercise accessible names; see `e2e-testing`.
3. **Component tests**: assert by role and name (Testing Library `getByRole("button", { name: "Save" })`); a test that cannot find the control by role has found a bug.
4. **Screen reader smoke test** for new widgets or flows: NVDA + Firefox/Chrome (Windows), VoiceOver + Safari (macOS/iOS), TalkBack (Android). Check: page title and headings announced, controls announce name/role/state, errors and status messages are read, dialogs announce their title.
5. **Zoom and reflow**: 200% text, 400% zoom, 320 px viewport; increased text spacing.
6. **Contrast**: check tokens once in the design system, then any new color pair in both themes.

Record what was tested and what was not; an untested state is a known gap, not a pass.
