# BaseToggle (`<base-toggle>`)

A framework-agnostic, accessible toggle switch built as a Vue 3 Custom Element with Shadow DOM encapsulation. It works natively in Vanilla HTML/JS, React, Vue 3, Nuxt, or any environment that supports Web Components.

## Tag Name

```html
<base-toggle></base-toggle>
```

---

## Props & Attributes

Boolean-like props (`checked`, `active`, `disabled`) accept either booleans or HTML attribute strings. Values `true`, `""` (bare HTML attribute), and `"true"` normalize to `true`; `false`, `"false"`, and `undefined` normalize to `false`.

| Prop | Attribute | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `checked` | `checked` | `boolean \| string` | `false` | Controls whether the switch is on. Takes precedence over `active` when both are provided. |
| `active` | `active` | `boolean \| string` | `false` | Backward-compatible alias for `checked`. |
| `label` | `label` | `string` | `undefined` | Visible label associated with the switch via `<label for>` and `aria-labelledby`. Clicking the label toggles the switch. |
| `description` | `description` | `string` | `undefined` | Optional helper text linked to the switch via `aria-describedby`. |
| `disabled` | `disabled` | `boolean \| string` | `false` | Disables pointer and keyboard interaction and dims the control. |
| `size` | `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Controls track, thumb, and typography scale. |
| `name` | `name` | `string` | `undefined` | Optional identifier included in the `change` event's `detail` payload. |

---

## Events

| Event | Bubbles | Composed | Payload (`event.detail`) | Description |
| :--- | :--- | :--- | :--- | :--- |
| `change` | `true` | `true` | `{ checked: boolean, name?: string }` | Dispatched as a native `CustomEvent` when the user toggles the switch. Because `composed: true` is set, the event crosses the Shadow DOM boundary to reach listeners in any framework. |

> **Note:** `name` is included in `event.detail` only when the `name` prop/attribute is provided.

---

## CSS Custom Properties

All styles are encapsulated inside Shadow DOM and inherit these semantic CSS variables from the host document or parent container:

| Property | Fallback | Used For |
| :--- | :--- | :--- |
| `--brand-primary` | `#00dc82` | Active track fill, active border, active glow, hover border, and focus-visible ring. |
| `--bg-tertiary` | `#334155` | Inactive track background. |
| `--text-main` | `#f8fafc` | Switch thumb fill and label text color. |
| `--text-muted` | `#94a3b8` | Description text color. |
| `--border-color` | `#334155` | Inactive track border color. |
| `--transition-fast` | `0.2s ease` | Track color/glow and thumb slide transitions. |

---

## Accessibility

- **Role & Semantics:** Renders a native `<button type="button" role="switch">` inside the Shadow DOM.
- **ARIA State:** Keeps `aria-checked` and `aria-disabled` synchronized with component state, and sets native `disabled` when disabled.
- **Labelling & Descriptions:** Links `label` using both `<label for>` (for native click forwarding and focus) and `aria-labelledby`, and links `description` with `aria-describedby`.
- **Keyboard Interaction:**
  - `Tab` / `Shift + Tab`: Moves focus to and from the switch.
  - `Space` / `Enter`: Toggles the switch when enabled (prevents default page scrolling on `Space`).
- **Focus Indicator:** Displays a high-contrast `:focus-visible` outline around the track using `--brand-primary`.
- **Reduced Motion:** Disables track and thumb transitions when `@media (prefers-reduced-motion: reduce)` is active.

---

## Usage Examples

### Vanilla HTML / JS

```html
<base-toggle
  id="notifications-toggle"
  name="notifications"
  label="Email notifications"
  description="Receive weekly release summaries and security alerts."
  size="md"
  checked
></base-toggle>

<script type="module">
  const toggle = document.getElementById('notifications-toggle');

  toggle.addEventListener('change', (event) => {
    const { checked, name } = event.detail;
    console.log(`${name} is now ${checked ? 'ON' : 'OFF'}`);
  });
</script>
```

### React (JSX / TSX)

Because React attaches listeners cleanly via `ref` for native custom events, bind `change` with `addEventListener` inside `useEffect`:

```tsx
import { useEffect, useRef, useState } from 'react';

type BaseToggleChangeEvent = CustomEvent<{ checked: boolean; name?: string }>;

declare global {
  namespace JSX {
    interface IntrinsicElements {
      'base-toggle': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          checked?: boolean | string;
          active?: boolean | string;
          label?: string;
          description?: string;
          disabled?: boolean | string;
          size?: 'sm' | 'md' | 'lg';
          name?: string;
        },
        HTMLElement
      >;
    }
  }
}

export function DarkModeSetting() {
  const [enabled, setEnabled] = useState(true);
  const toggleRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const el = toggleRef.current;
    if (!el) return;

    const handleChange = (event: Event) => {
      const { checked } = (event as BaseToggleChangeEvent).detail;
      setEnabled(checked);
    };

    el.addEventListener('change', handleChange);
    return () => el.removeEventListener('change', handleChange);
  }, []);

  return (
    <base-toggle
      ref={toggleRef}
      name="dark-mode"
      label="Dark mode"
      description="Use the high-contrast slate palette."
      checked={String(enabled)}
      size="lg"
    />
  );
}
```

### Vue 3 / Nuxt

Configure your bundler/runtime to treat `base-*` tags as custom elements (`isCustomElement: (tag) => tag.startsWith('base-')` in Vite/Nuxt `vue.compilerOptions`), then bind attributes and listen to `@change`:

```vue
<script setup lang="ts">
import { ref } from 'vue';

const betaFeatures = ref(false);

const onToggleChange = (event: Event) => {
  const { checked, name } = (
    event as CustomEvent<{ checked: boolean; name?: string }>
  ).detail;
  betaFeatures.value = checked;
  console.log(name, checked);
};
</script>

<template>
  <base-toggle
    name="beta-features"
    label="Beta features"
    description="Opt in to experimental workspace tools."
    size="sm"
    :checked="betaFeatures"
    @change="onToggleChange"
  />
</template>
```
