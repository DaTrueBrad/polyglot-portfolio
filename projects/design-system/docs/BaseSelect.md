# BaseSelect (`<base-select>`)

A framework-agnostic, Shadow DOM–encapsulated select component built as a Vue 3 Custom Element (`BaseSelect.ce.vue`). It implements the WAI-ARIA **combobox / listbox** pattern with full keyboard navigation, semantic CSS custom property theming, disabled options, validation feedback, and seamless interoperability across **Vanilla HTML/JS**, **React**, and **Vue 3 / Nuxt**.

- **Tag name:** `<base-select>`
- **Source:** `src/components/BaseSelect.ce.vue`

---

## Props

All props can be set as JavaScript properties, and string/primitive props can also be passed as HTML attributes.

| Prop | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `label` | `string` | `undefined` | Optional visible label associated with the trigger via `aria-labelledby` and `for`. |
| `placeholder` | `string` | `'Select an option...'` | Text displayed in the trigger button when no option is selected. |
| `options` | `Array<{ label: string; value: string; disabled?: boolean } \| string> \| string` | `[]` | List of selectable options. Accepts an array of strings, an array of option objects, **or a JSON-encoded string** of either format. Invalid JSON is handled gracefully (logs a warning and renders an empty list without crashing). |
| `value` | `string` | `undefined` | Controlled/initial selected option value. |
| `disabled` | `boolean \| string` | `false` | Disables the select trigger and closes the menu if currently open. Accepts booleans or HTML attribute strings (`disabled`, `disabled=""`, `disabled="true"`; `disabled="false"` evaluates to `false`). |
| `error` | `string` | `undefined` | Error message rendered below the control with `role="alert"`. Marks the trigger with `aria-invalid="true"` and overrides `hint` when present. |
| `hint` | `string` | `undefined` | Helper text rendered below the control and linked via `aria-describedby` when `error` is not set. |
| `name` | `string` | `undefined` | Optional field name echoed in the `change` event's `detail` object when defined. |

### `options` Format

`<base-select>` accepts three input shapes so it works identically in plain HTML attributes and JS frameworks:

1. **Array of strings** (each string is used as both `label` and `value`):
   ```js
   ['Rust', 'TypeScript', 'Python']
   ```
2. **Array of option objects** (supports distinct labels/values and per-option disabling):
   ```js
   [
     { label: 'Rust', value: 'rust' },
     { label: 'TypeScript', value: 'ts' },
     { label: 'Assembly (Coming soon)', value: 'asm', disabled: true }
   ]
   ```
3. **JSON string** (useful for static HTML attributes):
   ```html
   <base-select
     options='[{"label":"Rust","value":"rust"},{"label":"TypeScript","value":"ts"}]'
   ></base-select>
   ```

---

## Events

Events are dispatched from the `<base-select>` host element with `bubbles: true` and `composed: true`, so listeners attached to the element itself, ancestor containers, or `document` receive them across Shadow DOM boundaries.

| Event | Trigger | `event.detail` Shape |
| :--- | :--- | :--- |
| `change` | Fired when the user selects an enabled option whose `value` differs from the previously selected value. | `{ value: string; label: string; name?: string }` |

### Example `event.detail`

```json
{
  "value": "rust",
  "label": "Rust",
  "name": "primary-language"
}
```

> `name` is omitted from `event.detail` when the `name` prop is not set.

---

## CSS Custom Properties

Override any of these variables on `:root`, a parent container, or directly on `base-select` to theme the component across its Shadow DOM boundary.

| Custom Property | Fallback | Description |
| :--- | :--- | :--- |
| `--bg-primary` | `#0f172a` | Trigger button background color. |
| `--bg-secondary` | `#1e293b` | Dropdown listbox background, trigger hover background, and disabled trigger background. |
| `--bg-tertiary` | `#334155` | Background color for the currently highlighted (active/hovered) option. |
| `--border-color` | `#334155` | Default border color for the trigger and dropdown listbox. |
| `--brand-primary` | `#00dc82` | Accent color for focus/hover borders, focus ring, open chevron, selected option text, and checkmark icon. |
| `--text-main` | `#f8fafc` | Primary text color for the label, selected value, and enabled options. |
| `--text-muted` | `#94a3b8` | Muted text color for placeholder, chevron, disabled options, empty state, and hint text. |

### Layout

`:host` is styled with `display: block; width: 100%;` so the component naturally fills its container width.

---

## Accessibility & Keyboard Navigation

`<base-select>` implements the WAI-ARIA **combobox / listbox** pattern:

- **Trigger (`<button type="button">`):** `role="combobox"`, `aria-expanded`, `aria-haspopup="listbox"`, `aria-controls`, `aria-labelledby` (when `label` is set), `aria-activedescendant` (while open), `aria-invalid` (when `error` is set), and `aria-describedby` (referencing the error or hint element).
- **Popup (`<ul>`):** `role="listbox"`, `aria-labelledby`, `tabindex="-1"`. Kept in the DOM with `v-show` so `aria-controls` always points to an existing node.
- **Options (`<li>`):** `role="option"`, `aria-selected`, and `aria-disabled` (for disabled options).
- **Validation:** Error messages render with `role="alert"` for immediate screen reader announcement.
- **Outside click:** Uses `event.composedPath()` on the `document` click listener so clicking outside works correctly across Shadow DOM boundaries.

### Keyboard Controls

| Key | Closed State | Open State |
| :--- | :--- | :--- |
| `Enter` / `Space` | Opens dropdown; highlights the selected enabled option or the first enabled option. | Selects the active enabled option, closes dropdown, and returns focus to the trigger. |
| `ArrowDown` | Opens dropdown; highlights the selected enabled option or the first enabled option. | Moves active highlight to the next enabled option (wrapping around, skipping disabled options). |
| `ArrowUp` | Opens dropdown; highlights the selected enabled option or the last enabled option. | Moves active highlight to the previous enabled option (wrapping around, skipping disabled options). |
| `Home` | — | Jumps highlight to the first enabled option. |
| `End` | — | Jumps highlight to the last enabled option. |
| `Escape` | — | Closes dropdown and returns focus to the trigger. |
| `Tab` | Standard focus navigation. | Closes dropdown without trapping focus, allowing natural tab navigation. |

---

## Usage Examples

### Vanilla HTML / JavaScript

```html
<base-select
  id="language-select"
  label="Primary Language"
  name="language"
  placeholder="Choose a language..."
  hint="Select the runtime for this service."
  options='[
    { "label": "Rust", "value": "rust" },
    { "label": "TypeScript", "value": "ts" },
    { "label": "Python", "value": "py" },
    { "label": "Assembly (Legacy)", "value": "asm", "disabled": true }
  ]'
></base-select>

<script type="module">
  const select = document.getElementById('language-select');

  // Listen for the composed `change` CustomEvent
  select.addEventListener('change', (event) => {
    const { value, label, name } = event.detail;
    console.log({ name, value, label });
  });

  // You can also assign options as an array property
  // select.options = ['Rust', 'TypeScript', 'Python'];
</script>
```

### React (JSX / TSX)

Because React attaches listeners to custom elements cleanly via `addEventListener` on a `ref` (especially across React 18/19), passing JSON-serialized `options` or assigning via `ref` works reliably in both versions:

```tsx
import { useEffect, useRef, useState } from 'react';

interface Option {
  label: string;
  value: string;
  disabled?: boolean;
}

const OPTIONS: Option[] = [
  { label: 'Rust', value: 'rust' },
  { label: 'TypeScript', value: 'ts' },
  { label: 'Python', value: 'py' },
  { label: 'Assembly (Legacy)', value: 'asm', disabled: true },
];

export function LanguagePicker() {
  const selectRef = useRef<HTMLElement>(null);
  const [selected, setSelected] = useState('rust');

  useEffect(() => {
    const el = selectRef.current;
    if (!el) return;

    const handleChange = (event: Event) => {
      const { detail } = event as CustomEvent<{
        value: string;
        label: string;
        name?: string;
      }>;
      setSelected(detail.value);
    };

    el.addEventListener('change', handleChange);
    return () => el.removeEventListener('change', handleChange);
  }, []);

  return (
    <base-select
      ref={selectRef}
      label="Primary Language"
      name="language"
      value={selected}
      options={JSON.stringify(OPTIONS)}
      hint={`Selected: ${selected}`}
    />
  );
}
```

> **TypeScript tip:** Declare `base-select` in `JSX.IntrinsicElements` (or your `global.d.ts`) if your React project uses strict custom-element typing.

### Vue 3 / Nuxt

Configure Vite/Nuxt with `isCustomElement: (tag) => tag.startsWith('base-')` so Vue treats `<base-select>` as a native Web Component rather than resolving it as a Vue component.

```vue
<script setup lang="ts">
import { ref } from 'vue';

const selected = ref('rust');

const options = [
  { label: 'Rust', value: 'rust' },
  { label: 'TypeScript', value: 'ts' },
  { label: 'Python', value: 'py' },
  { label: 'Assembly (Legacy)', value: 'asm', disabled: true },
];

const onChange = (event: Event) => {
  const { detail } = event as CustomEvent<{
    value: string;
    label: string;
    name?: string;
  }>;
  selected.value = detail.value;
};
</script>

<template>
  <base-select
    label="Primary Language"
    name="language"
    :value="selected"
    :options.prop="options"
    hint="Choose your preferred stack."
    @change="onChange"
  />
</template>
```

> Use the `.prop` modifier (`:options.prop="options"`) in Vue 3 templates when passing an array directly to a Custom Element so it binds as a JavaScript property instead of serializing to `[object Object]`. Alternatively, pass `:options="JSON.stringify(options)"`.
