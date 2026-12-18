---
name: ui-ux-design
description: UX principles, screen states, visual hierarchy, design tokens, interaction, forms, responsive layout, WCAG 2.2 AA accessibility and microcopy, plus a review checklist. Use for any change to screens, components, forms, styles, copy or user flows.
---

# UI/UX Design

Make interfaces that help the user finish their task: clear, consistent, accessible and calm. Principles are framework-agnostic; examples use Vue 3 + TypeScript + plain CSS.

## When to use

- Building or changing a screen, component, form, style, copy or user flow (implementer)
- Reviewing a diff that touches templates, CSS or user-facing text (code-reviewer)
- Writing tests for UI states, keyboard paths and accessibility (tester, with `e2e-testing`)
- Designing a component library, theming or a new flow (architect)
- Component and state mechanics live in `vue-patterns`; general code quality in `coding-standards`; final gates in `verification-loop`

## References

- `references/accessibility.md` - read when building interactive widgets (dialogs, menus, tabs, comboboxes), fixing a11y findings, or testing with keyboard, axe or a screen reader
- `references/design-system.md` - read when adding or changing tokens, theming/dark mode, component APIs and variants, or auditing visual consistency
- `references/polish.md` - read when the UI works but feels off: jumpy, slow, flat, cramped, or missing micro-interactions

## Decide before you build

Write down, briefly: the user's goal on this screen, the primary action, what must be scanned first, target viewports, and which existing components and tokens apply. Reuse the project's design system before inventing anything. A tool used daily should be dense, quiet and scannable; a marketing page can be expressive. Do not force one onto the other.

## UX principles that drive decisions

- **User goal first.** Every element earns its place by helping the primary task. One primary action per view; secondary actions look secondary.
- **Visibility of system status.** Every action gets feedback: within 100 ms acknowledge, after ~1 s show progress, after ~10 s show progress with an estimate or let the user leave.
- **Match the real world.** Use the user's words, not internal jargon or database names.
- **User control and freedom.** Cancel, back, undo. Prefer undo over "Are you sure?" for reversible actions; confirm only destructive, irreversible ones and name the consequence.
- **Consistency.** Same thing, same name, same look, same place. Follow platform conventions (links navigate, buttons act).
- **Error prevention, then recovery.** Constrain input (pickers, masks, disabled-with-reason), set safe defaults; when errors happen, say what went wrong and how to fix it, keep the user's input.
- **Recognition over recall.** Show options, recent values and context instead of making users remember them.
- **Progressive disclosure.** Show what most users need; put advanced options one step away, never hidden without a cue.
- **Minimalist by default.** Remove, then group, then hide. Do not describe features in the UI when the controls can speak for themselves.

## Every-screen state checklist

For each screen or data-driven component, decide what the user sees and can do next. If a state does not apply, say why; "not tested" is not "not applicable".

| State | What good looks like |
|---|---|
| Loading | Stable layout (skeleton matching final shape); no spinner flash for < 300 ms; cancel where possible |
| Empty | Explain why it is empty and offer the next action ("No invoices yet. Create invoice") |
| Error | Specific cause in plain words, a recovery path (retry, edit, contact), input preserved |
| Success | Confirm what happened and what is next; offer undo when supported |
| Partial | Show what loaded; mark what failed and allow retrying just that part |
| Offline / slow | Say so; queue or disable actions that need the network; never lose data silently |
| Permission denied | Explain the access boundary and a safe path (request access, go back) |
| Long content | Long names, many items, huge numbers: truncate with full value available, wrap, paginate or virtualize |
| i18n | Text can grow 30-40% (German) or shrink (CJK); no fixed-width labels; dates, numbers, plurals via locale APIs; RTL if supported |

## Visual hierarchy and layout

- Hierarchy comes from size, weight, color and space, in that order of strength. Use as few levers as possible.
- Group related things by proximity; separate groups with space before reaching for borders or cards. Do not nest cards inside cards.
- Align to a grid; left-align text in LTR UIs; center only short, standalone content.
- **Spacing scale** (4 px base): 4, 8, 12, 16, 24, 32, 48, 64. Never arbitrary values like 13 px. Space inside a group < space between groups.
- **Type scale**: about 5-6 sizes (e.g. 12, 14, 16, 20, 24, 32), body >= 16 px on mobile, line-height 1.4-1.6 for body, 1.1-1.3 for headings, line length 45-75 characters. Use `rem` so user zoom works.
- **Color**: neutral base + one primary + semantic colors (success, warning, danger, info). Color never carries meaning alone: pair with icon, text or shape.
- **Contrast**: text 4.5:1, large text (>= 24 px or 19 px bold) 3:1, UI component boundaries, icons and focus rings 3:1, in every theme.
- **Design tokens**: all colors, spacing, radii, shadows, font sizes and durations come from CSS custom properties. No raw hex or px in components. See `references/design-system.md`.

```css
:root {
  --space-2: 0.5rem; --space-4: 1rem; --space-6: 1.5rem;
  --text-sm: 0.875rem; --text-md: 1rem; --text-lg: 1.25rem;
  --color-fg: #1a1a1a; --color-muted: #595959; --color-primary: #0b5fff;
  --radius-md: 8px; --duration-fast: 150ms;
}
```

## Interaction details

- **Affordance**: clickable things look clickable (buttons look like buttons, links are distinguishable without color alone).
- **States for every control**: default, hover, focus-visible, active/pressed, disabled, loading, selected/checked, invalid. Hover is a bonus; never the only way to reveal something (touch has no hover).
- **Focus**: always visible (`:focus-visible`, >= 2 px, 3:1 against adjacent colors); never `outline: none` without a replacement.
- **Disabled**: explain why (helper text or tooltip on a focusable wrapper), or keep enabled and validate on submit. Disabled controls are not a substitute for an error message.
- **Motion**: 150-300 ms, ease-out for enter, shorter exit; animate `transform` and `opacity` only; never `transition: all`. Motion must explain a change, not decorate. Respect reduced motion:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
```

- **Perceived performance**: skeletons over spinners for content; reserve space for images and async content (no layout shift); show results progressively.
- **Optimistic UI** for fast, likely-to-succeed, reversible actions (like, toggle, reorder): update immediately, roll back and explain on failure. Not for payments or destructive actions.
- **Prevent double submit**: disable or debounce the trigger while pending and show a loading label ("Saving...").

## Forms

- Every input has a visible `<label>`; placeholder is an example, never the label.
- Group with `<fieldset>`/`<legend>`; one column; order fields as users think about them; ask only what is needed (no redundant entry, WCAG 3.3.7).
- Mark required or optional consistently (mark the minority), with text, not only an asterisk.
- **Validation timing**: validate on blur or submit, not on every keystroke; once a field is invalid, re-validate on input so the error clears as soon as it is fixed. On submit, focus the first invalid field or an error summary.
- **Error messages** say what is wrong and how to fix it: "Enter a date after 01/01/2024", not "Invalid input". Place them next to the field, link with `aria-describedby`, set `aria-invalid`.
- Right input types and attributes: `type="email|tel|url|number"`, `inputmode`, `autocomplete` (`email`, `name`, `current-password`, `one-time-code`...), `enterkeyhint`. Allow paste, including in password and code fields.
- Keyboard: Enter submits, Tab order follows visual order, no keyboard traps.
- Server errors map back to fields when possible; keep all user input after a failure.

```vue
<script setup lang="ts">
import { useId } from "vue";
const email = defineModel<string>({ default: "" });
defineProps<{ error?: string }>();
const id = useId();
</script>

<template>
  <label :for="id">Email</label>
  <input :id="id" v-model="email" type="email" autocomplete="email"
    :aria-invalid="!!error" :aria-describedby="error ? `${id}-err` : undefined" />
  <p v-if="error" :id="`${id}-err`" class="field-error">{{ error }}</p>
</template>
```

## Responsive and touch

- Mobile-first CSS: base styles for small screens, `min-width` media or container queries to enhance.
- Fluid layouts (`flex`, `grid`, `minmax`, `clamp()`); avoid fixed heights on text containers.
- Reflow at 320 px wide and 400% zoom without horizontal scroll (except data tables, maps).
- Touch targets: WCAG minimum 24x24 CSS px; aim for 44x44 on touch. Expand small icons with padding or a pseudo-element; keep space between adjacent targets.
- Put primary actions within thumb reach on mobile; avoid hover-only menus; provide a single-pointer alternative for drag.
- Respect safe areas (`env(safe-area-inset-*)`) and do not block zoom.

## Accessibility essentials (WCAG 2.2 AA)

- **Semantics first**: `<button>` for actions, `<a href>` for navigation, landmarks (`header`, `nav`, `main`, `footer`), one `h1`, headings in order, lists as lists, tables for tabular data.
- **Keyboard**: everything operable by keyboard; logical focus order; no positive `tabindex`; Escape closes overlays; focus moves into dialogs and returns to the trigger on close; skip link to main.
- **Focus visible and not obscured** (2.4.7, 2.4.11): sticky headers and toasts must not cover the focused element.
- **Names**: every control has an accessible name; icon-only buttons get `aria-label`, the icon gets `aria-hidden="true"`.
- **ARIA only when HTML cannot**: no ARIA is better than wrong ARIA. If you add a role, you own its keyboard behavior.
- **Contrast**: 4.5:1 text, 3:1 large text and non-text UI.
- **Alt text**: describes purpose or content; `alt=""` for decorative images; no "image of".
- **Live regions**: `role="status"` (polite) for async results and toasts; `role="alert"` only for urgent errors. The region must exist before its text changes.
- **Route changes (SPA)**: update `document.title` and move focus to the new page heading or announce it.
- Full checklist, patterns and testing: `references/accessibility.md`.

## Copy and microcopy

- Plain, short, specific, in the user's language. Sentence case. Front-load the key word.
- Buttons say what happens: "Save changes", "Delete project", not "OK" / "Submit". Dialog buttons repeat the verb from the title.
- Links describe the destination; never "click here".
- Errors: what happened + how to fix, no blame, no codes alone, no ALL CAPS.
- Empty states: why empty + next action. Confirmation of destructive actions: name the object and the consequence ("Delete 3 files? This cannot be undone.").
- Same term for the same concept everywhere; keep copy in i18n files, not hard-coded, when the project localizes.

## Vue 3 notes

- Build accessible primitives once (`BaseButton`, `BaseField`, `BaseDialog`) and reuse; wrap native elements, pass `$attrs` through to the native control.
- `useId()` for label/description IDs; `useTemplateRef` to move focus after `nextTick()`.
- Model screen states explicitly (`status: 'idle' | 'loading' | 'success' | 'error'`) instead of loose booleans so impossible combinations cannot render.
- Use `<Transition>` with CSS classes for enter/leave; respect reduced motion in the CSS, not in JS.
- Prefer native `<dialog>` with `showModal()` for modals (built-in focus containment and Escape) or a vetted headless library.
- Keep presentational styles in scoped CSS using tokens; no inline style for theming.

## Review checklist (code-reviewer)

Report findings with file:line, severity and a concrete fix.

- [ ] Primary action is obvious; one primary per view; hierarchy readable at a glance
- [ ] Loading, empty, error, success, partial and permission states are handled (or justified as N/A)
- [ ] Long text, many items and translated text do not break layout
- [ ] Only tokens: no raw hex, px spacing or font sizes outside the token file
- [ ] Interactive elements are native (`button`, `a`, `input`) or fully keyboard-operable with correct role
- [ ] Every control has an accessible name; icon buttons labeled; decorative icons hidden
- [ ] Focus visible, logical order, managed for dialogs and route changes, not obscured
- [ ] Contrast 4.5:1 text, 3:1 UI, in light and dark themes; meaning not conveyed by color alone
- [ ] Forms: visible labels, correct `type`/`autocomplete`, errors linked and actionable, input kept on failure
- [ ] Async results announced via live region; double submit prevented
- [ ] Motion purposeful, `transform`/`opacity` only, reduced motion respected, no `transition: all`
- [ ] Layout works at 320 px, 400% zoom, touch targets >= 24 px (44 px preferred on touch)
- [ ] Copy: verbs on buttons, specific errors, consistent terms, no jargon
- [ ] Matches existing components and conventions unless there is a stated reason

## Verifying UI work

Source inspection alone does not pass a UI change. Render it: check target viewports, a keyboard-only pass, each applicable state, long content, and an automated axe scan (see `e2e-testing` and `references/accessibility.md`). Report anything untested rather than assuming it works.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
