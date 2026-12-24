# `<base-checkbox>`

A framework-agnostic checkbox Web Component built with Vue 3 Custom Elements and Shadow DOM. It supports checked, unchecked, and indeterminate states, rich slotted label content, helper descriptions, validation errors, animated SVG marks, and cross-framework `change` events.

- **Tag Name:** `<base-checkbox>`
- **Source:** `src/components/BaseCheckbox.ce.vue`

---

## Props

Boolean-like props (`checked`, `indeterminate`, `disabled`) accept either a boolean or a string. `true`, `""` (empty HTML boolean attribute), and `"true"` (case-insensitive) normalize to `true`; all other values normalize to `false`.

| Prop | Type | Default | Description |
| --- | --- | --- | --- |
| `checked` | `boolean \| string` | `false` | Controls whether the checkbox is checked. |
| `indeterminate` | `boolean \| string` | `false` | Displays a dash/minus icon and sets `aria-checked="mixed"`. Toggling the checkbox clears `indeterminate` and flips `checked`. |
| `label` | `string` | `undefined` | Plain-text label rendered beside the checkbox. Used as fallback when the default slot is empty. |
| `description` | `string` | `undefined` | Secondary helper text rendered below the label and linked via `aria-describedby`. |
| `disabled` | `boolean \| string` | `false` | Disables user interaction, keyboard toggling, and lowers visual opacity. |
| `error` | `string` | `undefined` | Displays a validation error message in `#ef4444`, marks the control invalid (`aria-invalid="true"`), and links the message via `aria-describedby`. |
| `name` | `string` | `undefined` | Field name forwarded to the internal `<input>` and included in the `change` event `detail`. |
| `value` | `string` | `undefined` | Field value forwarded to the internal `<input>` and included in the `change` event `detail`. |

---

## Slots

| Slot | Description |
| --- | --- |
| `default` | Rich label content (e.g., links, emphasized text). Overrides the `label` prop when non-empty. |

---

## Events

The component stops the native internal `<input>` `change` event (which cannot cross Shadow DOM) and dispatches a composed `CustomEvent` from its root element.

| Event | Bubbles | Composed | Description |
| --- | --- | --- | --- |
| `change` | `true` | `true` | Fired whenever the user toggles the checkbox. |

### `event.detail` Shape

```ts
interface BaseCheckboxChangeDetail {
  checked: boolean;
  value?: string;
  name?: string;
}
```

- `checked`: The new checked state after toggling (`indeterminate` is always cleared on toggle).
- `value`: The current `value` prop, if provided.
- `name`: The current `name` prop, if provided.

---

## CSS Custom Properties

Override these properties on `:root`, a parent container, or directly on `<base-checkbox>` to theme the component across the Shadow DOM boundary.

| Property | Fallback | Description |
| --- | --- | --- |
| `--brand-primary` | `#00dc82` | Checked/indeterminate fill, hover border, and `:focus-visible` outline color. |
| `--bg-primary` | `#0f172a` | Outer halo behind the `:focus-visible` outline. |
| `--bg-secondary` | `#1e293b` | Unchecked checkbox background color. |
| `--border-color` | `#334155` | Default unchecked border color. |
| `--text-main` | `#f8fafc` | Label text color. |
| `--text-muted` | `#94a3b8` | Description text color. |
| `--text-inverse` | `#0f172a` | Checkmark and indeterminate dash SVG stroke color. |

> **Note:** Error borders, focus ring, and error text use `#ef4444` to maintain clear validation semantics across themes.

---

## Accessibility

- **Native checkbox semantics:** Uses a visually hidden native `<input type="checkbox">` wrapped in a `<label>`, preserving native keyboard behavior (`Tab` to focus, `Space` to toggle) and label-click activation.
- **Indeterminate state:** Syncs the DOM `indeterminate` property (via Vue's `.prop` modifier) and sets `aria-checked="mixed"` when `indeterminate` is active, `"true"` when checked, and `"false"` when unchecked. Assistive technologies announce `"mixed"` for partial selections (such as "Select all" controls).
- **Descriptions & errors:** Automatically wires `description` and `error` IDs into `aria-describedby`. When `error` is set, `aria-invalid="true"` is applied and the error element uses `role="alert"` so updates are announced promptly.
- **Focus visibility:** Renders a high-contrast `:focus-visible` outline around the visual checkbox box when navigated via keyboard.
- **Reduced motion:** Honors `@media (prefers-reduced-motion: reduce)` by disabling box transitions and SVG draw animations.

---

## Usage Examples

### Vanilla HTML / JS

```html
<base-checkbox
  id="terms"
  name="terms"
  value="accepted"
  description="You can update your preferences at any time."
>
  I accept the <a href="/terms">Terms of Service</a>
</base-checkbox>

<base-checkbox
  id="select-all"
  label="Select all items"
  indeterminate
></base-checkbox>

<base-checkbox
  label="Required acknowledgement"
  error="Please check this box to continue."
></base-checkbox>

<script type="module">
  const terms = document.getElementById('terms');
  terms.addEventListener('change', (event) => {
    const { checked, name, value } = event.detail;
    console.log({ checked, name, value });
  });

  const selectAll = document.getElementById('select-all');
  selectAll.addEventListener('change', (event) => {
    // Toggling clears indeterminate automatically; keep attribute/prop synced if needed
    selectAll.indeterminate = false;
    selectAll.checked = event.detail.checked;
  });
</script>
```

### React (JSX / TSX)

Because `change` is a composed `CustomEvent`, attach an event listener via a `ref` in React 18 (or directly via `onChange` in React 19 Custom Element support).

```tsx
import { useEffect, useRef, useState } from 'react';

interface CheckboxChangeEvent extends Event {
  detail: {
    checked: boolean;
    value?: string;
    name?: string;
  };
}

export function NotificationPreference() {
  const checkboxRef = useRef<HTMLElement | null>(null);
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    const el = checkboxRef.current;
    if (!el) return;

    const onChange = (event: Event) => {
      const customEvent = event as CheckboxChangeEvent;
      setEnabled(customEvent.detail.checked);
    };

    el.addEventListener('change', onChange);
    return () => el.removeEventListener('change', onChange);
  }, []);

  return (
    <base-checkbox
      ref={checkboxRef}
      name="notifications"
      value="email"
      label="Email notifications"
      description="Receive weekly summaries and security alerts."
      checked={enabled ? 'true' : 'false'}
    />
  );
}
```

### Vue 3 / Nuxt

Ensure `<base-checkbox>` is configured as a custom element in your Vite/Nuxt compiler options (`isCustomElement: (tag) => tag.startsWith('base-')`), then bind props and listen to `@change`.

```vue
<script setup lang="ts">
import { ref, computed } from 'vue';

const items = ref([
  { id: 'a', label: 'Design tokens', checked: true },
  { id: 'b', label: 'Accessibility audit', checked: false },
]);

const allChecked = computed(() => items.value.every((item) => item.checked));
const someChecked = computed(
  () => items.value.some((item) => item.checked) && !allChecked.value
);

const onToggleAll = (event: CustomEvent<{ checked: boolean }>) => {
  const next = event.detail.checked;
  items.value.forEach((item) => {
    item.checked = next;
  });
};

const onToggleItem = (id: string, event: CustomEvent<{ checked: boolean }>) => {
  const item = items.value.find((entry) => entry.id === id);
  if (item) item.checked = event.detail.checked;
};
</script>

<template>
  <base-checkbox
    label="Select all tasks"
    :checked="allChecked"
    :indeterminate="someChecked"
    @change="onToggleAll"
  />

  <div v-for="item in items" :key="item.id">
    <base-checkbox
      :label="item.label"
      :name="item.id"
      :value="item.id"
      :checked="item.checked"
      @change="onToggleItem(item.id, $event)"
    />
  </div>
</template>
```
