# `<base-card>`

A framework-agnostic container Web Component built with Vue 3 Custom Elements (`BaseCard.ce.vue`) and Shadow DOM encapsulation. It provides surface variants (including true glassmorphism), optional `header` and `footer` slots that collapse automatically when unused, configurable padding scales, and opt-in interactive selection with pointer and keyboard support.

- **Custom Element Tag:** `<base-card>`
- **Source:** `src/components/BaseCard.ce.vue`

---

## Props

| Property | Attribute | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `variant` | `variant` | `'default' \| 'glass' \| 'outlined' \| 'elevated'` | `'default'` | Controls the visual surface treatment. `glass` applies a translucent surface with `backdrop-filter: blur(12px)`, `outlined` renders a transparent background with a crisp border, and `elevated` adds deeper drop shadows. Invalid values fall back to `'default'`. |
| `interactive` | `interactive` | `boolean \| string` | `false` | Enables pointer cursor, hover lift (`translateY(-4px)`), subtle neon accent border/glow, keyboard focusability (`tabindex="0"`), `role="button"`, and `select` event dispatching on click, `Enter`, or `Space`. Accepts boolean properties, presence attributes (`interactive`), or `'true'` / `'false'` strings. |
| `padding` | `padding` | `'none' \| 'sm' \| 'md' \| 'lg'` | `'md'` | Controls internal padding on the card sections (`0`, `0.75rem`, `1.5rem`, `2rem`). Header and footer use `75%` of the horizontal value vertically so dividers remain balanced. Use `'none'` for full-bleed media or custom layouts. Invalid values fall back to `'md'`. |

---

## Slots

| Name | Description |
| --- | --- |
| `header` | Optional top section with a bottom divider and semibold text styling. Automatically hidden (no empty space or divider) when no element or non-whitespace text node is assigned. |
| *(default)* | Main card body content. Expands (`flex: 1 1 auto`) to fill available vertical space when the host height is constrained. |
| `footer` | Optional bottom section with a top divider, muted text color, and smaller font size (`0.875rem`). Automatically hidden when no element or non-whitespace text node is assigned. |

Slot detection uses Shadow DOM `slotchange` events so dynamically added or removed light DOM content toggles header/footer dividers automatically. Default outer margins on slotted children inside `header` and `footer` (as well as the first and last children of the body) are reset to keep spacing predictable.

---

## Events

| Event | Detail | Bubbles | Composed | Description |
| --- | --- | --- | --- | --- |
| `select` | `{}` | Yes | Yes | Dispatched from the card root element when `interactive` is truthy and the user clicks the card or presses `Enter` / `Space` while the card itself has focus. Crosses the Shadow DOM boundary (`composed: true`). |

---

## CSS Custom Properties

All tokens are read from the inheritance chain so you can theme `<base-card>` globally (on `:root`) or per instance (on `base-card` or a wrapper element).

| Property | Fallback | Description |
| --- | --- | --- |
| `--card-bg` | `var(--bg-secondary, #1e293b)` | Primary surface background for `default` and `elevated` variants, and base tint mixed into `glass` (`55%` opacity via `color-mix`). |
| `--bg-secondary` | `#1e293b` | Secondary surface fallback used when `--card-bg` is not defined. |
| `--border-color` | `#334155` | Border color and section divider color (`default`, `outlined`, and `elevated` variants). |
| `--brand-primary` | `#00dc82` | Accent color for the interactive hover border, primary glow, and `:focus-visible` outline. |
| `--brand-secondary` | `#d946ef` | Secondary accent color blended into the interactive hover glow. |
| `--text-main` | `#f8fafc` | Text color for the `header` and default body slots. |
| `--text-muted` | `#94a3b8` | Text color for the `footer` slot. |
| `--transition-smooth` | `0.3s cubic-bezier(0.4, 0, 0.2, 1)` | Duration and easing function for transform, border, shadow, and background transitions. |

---

## Accessibility Notes

- **Host layout:** `:host { display: block; }` gives predictable sizing and keyboard focus geometry inside flex, grid, or block layouts.
- **Interactive semantics:** When `interactive` is enabled, the inner card root receives `role="button"` and `tabindex="0"`. Pressing `Enter` or `Space` prevents default page scrolling and dispatches `select`.
- **Nested interactive elements:** Keyboard activation (`Enter` / `Space`) only fires when the card element itself has focus (`event.target === card`), avoiding interference with slotted buttons, links, or form inputs. As a general ARIA best practice, avoid making a card `interactive` if it already wraps primary buttons or links—prefer a static card with explicit action controls inside it.
- **Focus indicator:** Interactive cards render a high-visibility `2px solid` `:focus-visible` outline using `--brand-primary` with a `3px` offset.
- **Reduced motion:** Honors `@media (prefers-reduced-motion: reduce)` by disabling transitions and hover/active vertical transforms.

---

## Usage Examples

### Vanilla HTML / JS

```html
<base-card variant="glass" padding="md">
  <h3 slot="header">Glassmorphism Card</h3>
  <p>Place this card over a gradient or grid background to showcase the blur.</p>
  <small slot="footer">Updated today</small>
</base-card>

<base-card id="project-card" variant="elevated" interactive>
  <h3 slot="header">Interactive Card</h3>
  <p>Click me or press Enter / Space while focused.</p>
</base-card>

<script type="module">
  import './path/to/design-system/main.js';

  const card = document.getElementById('project-card');
  card?.addEventListener('select', (event) => {
    console.log('Card selected:', event.detail);
  });
</script>
```

### React (JSX / TSX)

Attach a listener to the custom `select` event with a ref (React's synthetic event system does not map custom events automatically in React 18 and earlier).

```tsx
import { useEffect, useRef } from 'react';

export function FeatureCard() {
  const cardRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = cardRef.current;
    if (!el) return;

    const onSelect = (event: Event) => {
      console.log('Card selected:', (event as CustomEvent).detail);
    };

    el.addEventListener('select', onSelect);
    return () => el.removeEventListener('select', onSelect);
  }, []);

  return (
    <base-card
      ref={cardRef}
      variant="outlined"
      padding="lg"
      interactive="true"
    >
      <h3 slot="header">React Integration</h3>
      <p>Works directly as a native Custom Element inside JSX.</p>
      <small slot="footer">Select to inspect</small>
    </base-card>
  );
}
```

### Vue 3 / Nuxt

Configure Vue's compiler to treat `base-*` tags as native custom elements (e.g., `isCustomElement: (tag) => tag.startsWith('base-')` in Vite/Nuxt config).

```vue
<script setup lang="ts">
const handleSelect = (event: CustomEvent) => {
  console.log('Card selected:', event.detail);
};
</script>

<template>
  <base-card
    variant="glass"
    padding="md"
    interactive
    @select="handleSelect"
  >
    <h3 slot="header">Architecture Card</h3>
    <p>This content is projected via native Shadow DOM slots.</p>
    <small slot="footer">Last updated: Today</small>
  </base-card>
</template>
```
