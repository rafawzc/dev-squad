# Design system: tokens, components, theming, audit

Back to `../SKILL.md`. A design system is the set of decisions (tokens) plus the components that apply them. Extend what the project already has before creating anything new.

## Tokens in three layers

1. **Primitive** - raw values, never used directly in components: `--blue-600: #0b5fff; --gray-900: #1a1a1a;`
2. **Semantic** - intent, what components use: `--color-bg`, `--color-fg`, `--color-muted`, `--color-primary`, `--color-danger`, `--color-border`, `--color-focus`
3. **Component** (optional) - local overrides: `--button-bg: var(--color-primary);`

```css
:root {
  /* spacing: 4px base */
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem; --space-4: 1rem;
  --space-6: 1.5rem; --space-8: 2rem; --space-12: 3rem; --space-16: 4rem;
  /* type */
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-md: 1rem;
  --text-lg: 1.25rem; --text-xl: 1.5rem; --text-2xl: 2rem;
  --leading-tight: 1.25; --leading-normal: 1.5;
  --weight-regular: 400; --weight-medium: 500; --weight-bold: 700;
  /* shape and depth */
  --radius-sm: 4px; --radius-md: 8px; --radius-lg: 12px; --radius-full: 9999px;
  --shadow-sm: 0 1px 2px rgb(0 0 0 / 0.06), 0 1px 3px rgb(0 0 0 / 0.1);
  --shadow-md: 0 4px 6px rgb(0 0 0 / 0.07), 0 2px 4px rgb(0 0 0 / 0.06);
  /* motion */
  --duration-fast: 150ms; --duration-base: 200ms; --duration-slow: 300ms;
  --ease-out: cubic-bezier(0.2, 0, 0, 1);
  /* layers */
  --z-dropdown: 100; --z-sticky: 200; --z-modal: 300; --z-toast: 400;
}
```

Rules:
- Name by purpose (`--color-danger`), not appearance (`--red`).
- Keep scales short; a value outside the scale needs a reason or a new token.
- Every semantic color pair (fg on bg, primary text on primary bg, border on bg) is contrast-checked once, per theme.
- Keep tokens in one file the whole app imports; if the project uses a tokens JSON or a CSS framework config, that is the source of truth.

## Theming and dark mode

Swap semantic tokens, never component CSS:

```css
:root { color-scheme: light; --color-bg: #ffffff; --color-fg: #1a1a1a; --color-muted: #595959; --color-border: #d0d0d0; }
:root[data-theme="dark"] { color-scheme: dark; --color-bg: #121212; --color-fg: #ededed; --color-muted: #a3a3a3; --color-border: #3a3a3a; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { color-scheme: dark; --color-bg: #121212; --color-fg: #ededed; --color-muted: #a3a3a3; --color-border: #3a3a3a; }
}
```

- Default to the OS preference; let the user override; persist the choice; apply it before first paint to avoid a flash.
- Dark mode is not inverted light mode: avoid pure black/white, lower saturation of accents, express elevation with lighter surfaces rather than heavier shadows.
- Check images, charts, focus rings, scrollbars (`color-scheme`), form controls and embedded content in both themes.
- Support `forced-colors: active` (Windows High Contrast): do not rely on background images or box-shadows for meaning; use `outline` and borders.

## Component API design (Vue 3)

- **Small, composable, predictable.** A component does one job; compose instead of adding flags.
- **Variants as a typed union, not booleans**: `variant: 'primary' | 'secondary' | 'ghost' | 'danger'`, `size: 'sm' | 'md' | 'lg'`. Booleans like `primary`, `big`, `outlined` create impossible combinations.
- **Native behavior preserved**: wrap the native element, forward `$attrs` to it, keep `type`, `disabled`, `aria-*` working.
- **Slots for content, props for configuration**: icons and rich content via slots; avoid `label`, `labelHtml`, `labelIcon` sprawl.
- **Controlled via `defineModel`** for inputs; emit semantic events (`select`, `close`), not DOM details.
- **Accessible by default**: the component guarantees name, role, focus style and keyboard behavior, so callers cannot forget.
- **States built in**: `loading`, `disabled`, `invalid` handled inside the component with consistent visuals.

```vue
<script setup lang="ts">
withDefaults(defineProps<{
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  disabled?: boolean;
}>(), { variant: "secondary", size: "md", loading: false, disabled: false });
</script>

<template>
  <button class="btn" :class="[`btn--${variant}`, `btn--${size}`]"
    :aria-busy="loading || undefined" :disabled="disabled || loading">
    <span v-if="loading" class="btn__spinner" aria-hidden="true" />
    <slot />
  </button>
</template>

<style scoped>
.btn {
  display: inline-flex; align-items: center; gap: var(--space-2);
  min-height: 2.75rem; padding-inline: var(--space-4);
  border-radius: var(--radius-md); font-weight: var(--weight-medium);
  transition-property: background-color, box-shadow, transform;
  transition-duration: var(--duration-fast);
}
.btn:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
.btn--primary { background: var(--color-primary); color: var(--color-on-primary); }
</style>
```

When adding a component, document: purpose, when not to use it, props/variants, states, keyboard behavior, and an example. Check if one already exists first (`search-first`).

## Consistency audit

Score each 0-10 with file:line examples and a fix:

| Dimension | Ask |
|---|---|
| Color | Only tokens? Count distinct raw hex values in styles |
| Typography | Clear h1 > h2 > body > caption? How many distinct font sizes/weights? |
| Spacing | On the scale, or arbitrary (13px, 18px)? |
| Components | Do similar elements look and behave the same? Duplicated buttons/inputs? |
| Responsive | Fluid, or broken between breakpoints? |
| Dark mode | Complete, or missed surfaces/images/focus? |
| Motion | Purposeful and consistent durations, or ad hoc? |
| Accessibility | Contrast, focus, targets, labels |
| Density | Matches the use case (tool vs marketing)? |
| Polish | Hover/focus/loading/empty states present? |

Useful greps: raw colors `#[0-9a-fA-F]{3,8}\b|rgb\(` outside the token file; raw spacing `\b\d+px` in `margin|padding|gap`; `transition: all`; `outline: none`; `!important`; `z-index: \d{3,}`.

## Generic-template smells

Gradients on everything, purple-to-blue defaults, glassmorphism without purpose, decorative blobs, cards in cards, oversized vague hero copy, uniform heavy rounding, scroll animations everywhere, one hue family for the whole UI. Replace with decisions grounded in the product's purpose and audience.
