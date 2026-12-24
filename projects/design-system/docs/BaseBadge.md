# `<base-badge>`

A compact, framework-agnostic Web Component for displaying status indicators, short labels, metadata tags, and numeric counters. Built with Vue 3 Custom Elements (`BaseBadge.ce.vue`) and encapsulated inside Shadow DOM, `<base-badge>` works natively in Vanilla HTML/JS, React, Vue 3, Nuxt, or any other frontend stack.

---

## `<base-badge>` vs. `<base-chip>`

While both components share a compact pill aesthetic, they serve distinct purposes:

| Aspect | `<base-badge>` | `<base-chip>` |
| :--- | :--- | :--- |
| **Role** | Non-interactive status, label, or counter | Interactive tag, filter, or selection |
| **Interactivity** | Display-only (no click/remove actions) | Supports `clickable`, `active`, and `removable` states with events |
| **Size & Density** | Extra compact (`sm` / `md` / `lg`) with tabular numerals | Larger touch-friendly pill |
| **Status Indicators** | Built-in `dot` and animated `pulse` indicator | No built-in status dot |
| **Typical Use Cases** | "Live", "Beta", build status, unread counts (`12`), version tags (`v2.4`) | Filter toggles, selected categories, removable search tags |

---

## Props

All boolean props accept both native boolean properties (`true` / `false`) and HTML string attributes (`dot`, `dot="true"`, `dot="false"`, `pill="false"`).

| Prop | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `variant` | `'primary' \| 'secondary' \| 'success' \| 'warning' \| 'error' \| 'neutral'` | `'primary'` | Visual color scheme matched to semantic status or brand palette. Unknown values fall back to `'primary'`. |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Controls padding, font size, gap, and dot diameter. Unknown values fall back to `'md'`. |
| `pill` | `boolean \| string` | `true` | Renders a full pill (`9999px` radius) when truthy, or a subtle rounded rectangle (`0.375rem` radius) when `false` / `"false"`. |
| `dot` | `boolean \| string` | `false` | Displays a small leading status indicator dot. |
| `pulse` | `boolean \| string` | `false` | Adds a subtle pulsing ring animation around the dot for live/online status indicators. Only renders when `dot` is enabled. |
| `label` | `string` | `undefined` | Optional fallback text rendered when the default slot is empty. |

> **Attribute vs. property note:** In HTML, `pill` defaults to `true`, so to render a rounded rectangle you must explicitly pass `pill="false"` (or `:pill="false"` in Vue). Passing `dot` or `pulse` as bare boolean attributes enables them.

---

## Slots

| Slot | Description |
| :--- | :--- |
| `default` | Primary badge content (text, count, or screen-reader-only text). Falls back to the `label` prop when empty. |

---

## CSS Custom Properties

`<base-badge>` inherits theme variables from its host document through Shadow DOM. All variables have built-in fallbacks tuned for the portfolio's dark-mode neon palette.

### Theme / Palette Tokens

| Custom Property | Fallback | Used By |
| :--- | :--- | :--- |
| `--brand-primary` | `#00dc82` | `primary` variant accent, border, dot, and tinted background |
| `--brand-secondary` | `#d946ef` | `secondary` variant accent, border, dot, and tinted background |
| `--text-muted` | `#94a3b8` | `neutral` variant text, dot, and border tint |
| `--bg-tertiary` | `#334155` | `neutral` variant background |

### Per-Instance Override Tokens

| Custom Property | Default | Description |
| :--- | :--- | :--- |
| `--badge-bg` | Variant background | Overrides the badge background color. |
| `--badge-color` | Variant text color | Overrides the badge text color. |
| `--badge-border` | Variant border color | Overrides the badge border color. |
| `--badge-dot-color` | Variant dot color | Overrides the status indicator dot color. |
| `--badge-radius` | `9999px` (pill) / `0.375rem` (rounded) | Overrides the border radius. |
| `--badge-font-family` | `inherit` | Overrides the font family. |
| `--badge-font-weight` | `600` | Overrides the font weight. |

### Shadow Parts

For targeted styling from outside the Shadow DOM, the component also exposes:

- `::part(badge)` — Outer badge `<span>`
- `::part(dot)` — Status indicator dot `<span>`
- `::part(content)` — Text/slot wrapper `<span>`

---

## Accessibility & Reduced Motion

- **Semantic markup:** Renders as an inline `<span>` (and `:host { display: inline-flex; }`), so it does not imply interactivity or steal keyboard focus.
- **Decorative indicator:** The status dot and pulsing ring carry `aria-hidden="true"` so assistive technologies do not announce empty decorative elements.
- **Accessible status text:** Always provide meaningful text via the default slot or `label` prop (for example, `<base-badge dot pulse>Live</base-badge>`). If you render a **dot-only** badge without visible text, supply an accessible name via `aria-label` on `<base-badge>` or place visually hidden text in the slot:
  ```html
  <base-badge variant="success" dot pulse aria-label="Service online"></base-badge>
  ```
- **Dynamic announcements:** For badges that represent live-updating counts or connection states (e.g., online → offline), add `role="status"` and/or `aria-live="polite"` on the host element or an enclosing container.
- **Tabular numerals:** Uses `font-variant-numeric: tabular-nums` so numeric counters remain visually steady as digits change.
- **Color contrast:** Pair semantic color variants with concise text labels—do not rely on color alone to convey status. The default neon palette is optimized for dark surfaces; when embedding on light surfaces, override `--badge-bg`, `--badge-color`, and `--badge-border` for sufficient contrast.
- **Reduced motion:** Honors `@media (prefers-reduced-motion: reduce)` by disabling both the dot pulse keyframe animation and color transitions, hiding the pulsing halo ring while keeping the static status dot visible.

---

## Usage Examples

### Vanilla HTML / JS

```html
<!-- Basic status & label badges -->
<base-badge variant="primary">New</base-badge>
<base-badge variant="secondary" label="Beta"></base-badge>
<base-badge variant="neutral" pill="false">v2.4.0</base-badge>

<!-- Live pulsing indicator -->
<base-badge variant="success" dot pulse>Live</base-badge>
<base-badge variant="warning" dot>Degraded</base-badge>
<base-badge variant="error" dot>Offline</base-badge>

<!-- Dot-only status indicator with accessible label -->
<base-badge variant="success" dot pulse aria-label="API online"></base-badge>

<!-- Sizes & numeric counter -->
<base-badge size="sm" variant="primary">3</base-badge>
<base-badge size="md" variant="primary">12</base-badge>
<base-badge size="lg" variant="primary">99+</base-badge>

<script type="module">
  // Update attributes or properties dynamically
  const statusBadge = document.querySelector('#api-status');
  if (statusBadge) {
    statusBadge.setAttribute('variant', 'warning');
    statusBadge.setAttribute('pulse', 'false');
    statusBadge.textContent = 'Syncing';
  }
</script>
```

### React (JSX / TSX)

In React 19+, custom elements are supported natively. For earlier React versions or strict TypeScript, add an intrinsic element declaration so `<base-badge>` type-checks cleanly:

```tsx
// types/custom-elements.d.ts
import type { HTMLAttributes } from 'react';

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'base-badge': HTMLAttributes<HTMLElement> & {
        variant?: 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'neutral';
        size?: 'sm' | 'md' | 'lg';
        pill?: boolean | string;
        dot?: boolean | string;
        pulse?: boolean | string;
        label?: string;
      };
    }
  }
}
```

```tsx
export function ServiceStatus({ online, unreadCount }: { online: boolean; unreadCount: number }) {
  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem' }}>
      <base-badge
        variant={online ? 'success' : 'error'}
        dot
        pulse={online ? 'true' : 'false'}
        role="status"
      >
        {online ? 'Online' : 'Offline'}
      </base-badge>

      <base-badge variant="primary" size="sm" pill="false">
        {unreadCount}
      </base-badge>
    </div>
  );
}
```

### Vue 3 / Nuxt

Configure Vite / Nuxt to treat `base-*` tags as native custom elements so Vue does not try to resolve them as Vue components:

```ts
// vite.config.ts (or nuxt.config.ts under vue.compilerOptions)
vue({
  template: {
    compilerOptions: {
      isCustomElement: (tag) => tag.startsWith('base-'),
    },
  },
})
```

```vue
<script setup lang="ts">
import { ref } from 'vue';

const isLive = ref(true);
const buildNumber = ref(142);
</script>

<template>
  <div class="status-row">
    <base-badge
      :variant="isLive ? 'success' : 'neutral'"
      :dot="true"
      :pulse="isLive"
      role="status"
    >
      {{ isLive ? 'Live Stream' : 'Standby' }}
    </base-badge>

    <base-badge variant="secondary" :pill="false" size="sm">
      Build #{{ buildNumber }}
    </base-badge>

    <base-badge
      variant="primary"
      style="--badge-bg: rgba(56, 189, 248, 0.15); --badge-color: #38bdf8; --badge-border: rgba(56, 189, 248, 0.4);"
    >
      Custom Theme
    </base-badge>
  </div>
</template>
```
