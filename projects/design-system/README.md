# Polyglot Design System

A **framework-agnostic UI component library** built with Vue 3 Custom Elements (`*.ce.vue`) and native Shadow DOM encapsulation. Bundled as a self-contained ES module (`dist/design-system.js`), every component can be dropped into **Vanilla HTML/JS**, **React**, **Vue 3 / Nuxt**, **Angular**, or **Svelte** with zero runtime framework coupling.

---

## Core Engineering Principles

1. **Shadow DOM Encapsulation:** Component styles live inside Shadow DOM so internal CSS never leaks out and host CSS never breaks components.
2. **Framework-Agnostic Events:** Interactive components dispatch standard `CustomEvent`s with `{ bubbles: true, composed: true, detail }` so listeners work consistently across Shadow DOM boundaries.
3. **HTML & JS Ergonomics:** Boolean and structured props accept both native JS properties and HTML string attributes (e.g., `options` accepts an array or JSON string).
4. **Accessibility First:** Built around WAI-ARIA authoring practices (`role="switch"`, `role="combobox"`, `role="dialog"`, `role="alert"`/`role="status"`, `aria-checked="mixed"`, keyboard navigation, focus management, and `prefers-reduced-motion`).
5. **CSS Custom Property Theming:** All components inherit semantic CSS tokens from the host document with dark-mode-ready fallbacks.

---

## Quick Start

Build the self-contained ES bundle:

```bash
npm install
npm run build
```

This outputs `dist/design-system.js`, which registers all `<base-*>` Custom Elements automatically when imported.

### Vanilla HTML / JS

```html
<script type="module" src="./dist/design-system.js"></script>

<base-card variant="glass">
  <h3 slot="header">Hello Web Components</h3>
  <base-alert variant="success" title="Ready" message="Loaded with zero framework dependencies."></base-alert>
  <base-toggle id="mode" label="Enable live updates" checked></base-toggle>
</base-card>

<script type="module">
  document.getElementById('mode').addEventListener('change', (e) => {
    console.log('Checked:', e.detail.checked);
  });
</script>
```

### React (JSX / TSX)

Import the bundle once in your app entry (e.g., `main.tsx`), then render `<base-*>` tags directly. For React 18 and earlier, attach listeners for custom events via `ref` + `addEventListener` (React 19 also supports custom element events natively).

```tsx
import { useEffect, useRef, useState } from 'react';
import './dist/design-system.js';

export function SettingsPanel() {
  const toggleRef = useRef<HTMLElement | null>(null);
  const [enabled, setEnabled] = useState(true);

  useEffect(() => {
    const el = toggleRef.current;
    if (!el) return;
    const onChange = (e: Event) => setEnabled((e as CustomEvent<{ checked: boolean }>).detail.checked);
    el.addEventListener('change', onChange);
    return () => el.removeEventListener('change', onChange);
  }, []);

  return (
    <base-toggle
      ref={toggleRef}
      label="Notifications"
      checked={String(enabled)}
    />
  );
}
```

### Vue 3 / Nuxt

Configure `isCustomElement` in Vite or Nuxt so Vue treats `<base-*>` tags as native Custom Elements:

```ts
// vite.config.ts (or nuxt.config.ts under vue.compilerOptions)
compilerOptions: {
  isCustomElement: (tag) => tag.startsWith('base-')
}
```

```vue
<script setup lang="ts">
import { ref } from 'vue';
const selected = ref('rust');
const options = [
  { label: 'Rust', value: 'rust' },
  { label: 'TypeScript', value: 'ts' },
  { label: 'Python', value: 'py' },
];
</script>

<template>
  <base-select
    label="Primary Language"
    :value="selected"
    :options.prop="options"
    @change="(e: CustomEvent) => (selected = e.detail.value)"
  />
</template>
```

---

## Theming Tokens

Override any of these CSS custom properties on `:root` or a wrapper element:

| Token | Default Fallback | Role |
| :--- | :--- | :--- |
| `--bg-primary` | `#0f172a` | Primary surface / input background |
| `--bg-secondary` | `#1e293b` | Elevated surface / card / dropdown background |
| `--bg-tertiary` | `#334155` | Subtle hover surface / inactive track |
| `--card-bg` | `#1e293b` | Card surface background |
| `--border-color` | `#334155` | Component borders and dividers |
| `--text-main` | `#f8fafc` | Primary foreground text |
| `--text-muted` | `#94a3b8` | Secondary descriptions, hints, placeholders |
| `--text-inverse` | `#0f172a` | High-contrast text/icons on primary accent fills |
| `--brand-primary` | `#00dc82` | Primary accent, active states, focus rings |
| `--brand-secondary` | `#d946ef` | Secondary accent and interactive hover highlights |
| `--brand-tertiary` | `#8b5cf6` | Optional tertiary accent |

---

## Component Catalog (17 Elements)

### Form Controls
| Component | Tag | Documentation |
| :--- | :--- | :--- |
| `BaseButton` | `<base-button>` | Primary, outline, and ghost buttons |
| `BaseInput` | `<base-input>` | Text input with label, hint, and validation error |
| `BaseSelect` | `<base-select>` | [docs/BaseSelect.md](./docs/BaseSelect.md) |
| `BaseCheckbox` | `<base-checkbox>` | [docs/BaseCheckbox.md](./docs/BaseCheckbox.md) |
| `BaseToggle` | `<base-toggle>` | [docs/BaseToggle.md](./docs/BaseToggle.md) |

### Feedback & Status
| Component | Tag | Documentation |
| :--- | :--- | :--- |
| `BaseAlert` | `<base-alert>` | [docs/BaseAlert.md](./docs/BaseAlert.md) |
| `BaseBadge` | `<base-badge>` | [docs/BaseBadge.md](./docs/BaseBadge.md) |
| `BaseProgress` | `<base-progress>` | Accessible progress bar with percentage label |
| `BaseSkeleton` | `<base-skeleton>` | [docs/BaseSkeleton.md](./docs/BaseSkeleton.md) |
| `BaseToast` | `<base-toast>` | Floating ARIA live-region toast notification |

### Layout, Data Display & Navigation
| Component | Tag | Documentation |
| :--- | :--- | :--- |
| `BaseAccordion` | `<base-accordion>` | Expandable disclosure section |
| `BaseAvatar` | `<base-avatar>` | Circular avatar with initials fallback |
| `BaseCard` | `<base-card>` | [docs/BaseCard.md](./docs/BaseCard.md) |
| `BaseChip` | `<base-chip>` | Interactive/removable filter chip |
| `BaseModal` | `<base-modal>` | Focus-trapped ARIA dialog with Escape support |
| `BaseTabs` | `<base-tabs>` | W3C keyboard-navigable tablist and panels |
| `BaseTooltip` | `<base-tooltip>` | Hover/focus tooltip with `aria-describedby` |
