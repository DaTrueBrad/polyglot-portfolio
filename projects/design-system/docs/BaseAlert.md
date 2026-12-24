# BaseAlert (`<base-alert>`)

A framework-agnostic inline alert and callout banner built as a Vue 3 Custom Element (`BaseAlert.ce.vue`) with Shadow DOM encapsulation. It provides semantic status variants (`info`, `success`, `warning`, `error`) with distinct inline SVG icons and accent borders, optional `title` and `message` props alongside rich slotted body content and an `actions` slot, controlled or uncontrolled dismissal, smooth fade/collapse transitions, and accessible live-region semantics.

- **Custom Element Tag:** `<base-alert>`
- **Source:** `src/components/BaseAlert.ce.vue`

---

## Props

Boolean-like props (`dismissible`, `open`) accept either booleans or HTML attribute strings. Values `true`, `""` (bare HTML attribute), and `"true"` normalize to `true`; `false` and `"false"` normalize to `false`.

| Prop | Attribute | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `variant` | `variant` | `'info' \| 'success' \| 'warning' \| 'error'` | `'info'` | Controls the semantic accent color, tinted surface, inline icon, and ARIA role (`status` vs `alert`). Invalid values fall back to `'info'`. |
| `title` | `title` | `string` | `undefined` | Optional bold heading displayed at the top of the alert. |
| `message` | `message` | `string` | `undefined` | Optional plain-text body message. Can be used alone or alongside rich content in the default slot. |
| `dismissible` | `dismissible` | `boolean \| string` | `false` | Renders a dismiss (`×`) button that dispatches the `dismiss` event and hides the alert when uncontrolled. |
| `open` | `open` | `boolean \| string` | `true` *(uncontrolled when omitted)* | Controls visibility. Omit `open` for uncontrolled mode (self-dismissing on click). Provide `open` (attribute or property) for controlled mode, where the alert emits `dismiss` without hiding itself until the host updates `open` to `false`. |

---

## Slots

| Name | Description |
| :--- | :--- |
| *(default)* | Optional rich body content (paragraphs, links, code snippets, lists). Automatically collapsed when empty so alerts using only `title` or `message` have no extra spacing. Outer margins on the first and last slotted elements are reset. |
| `actions` | Optional container for action buttons or links rendered beneath the body content. Automatically collapsed when no element or non-whitespace text node is assigned. |

Slot presence is tracked via Shadow DOM `slotchange` events so dynamically added or removed light DOM content updates layout cleanly.

---

## Events

| Event | Bubbles | Composed | Payload (`event.detail`) | Description |
| :--- | :--- | :--- | :--- | :--- |
| `dismiss` | `true` | `true` | `{ variant: 'info' \| 'success' \| 'warning' \| 'error' }` | Dispatched as a native `CustomEvent` from the alert root element when the dismiss button is clicked. Because `composed: true` is set, the event crosses the Shadow DOM boundary to reach listeners in any framework. |

In **uncontrolled mode** (`open` omitted), clicking dismiss dispatches `dismiss` and then transitions the alert closed. In **controlled mode** (`open` provided), clicking dismiss dispatches `dismiss` so the parent application can decide whether to set `open` to `false`.

---

## CSS Custom Properties

All styles are encapsulated inside Shadow DOM and inherit these custom properties from `:root` or any ancestor container:

| Property | Fallback | Used For |
| :--- | :--- | :--- |
| `--bg-secondary` | `#1e293b` | Base alert surface mixed with a translucent variant tint. |
| `--text-main` | `#f8fafc` | Title color and dismiss button hover/focus color. |
| `--text-muted` | `#94a3b8` | Message/body text color and default dismiss button icon color. |
| `--border-color` | `#334155` | Base outer border color blended with the variant accent. |
| `--brand-primary` | `#00dc82` | Accent color for the `success` variant. |
| `--alert-info-color` | `#38bdf8` | Accent color override for the `info` variant (e.g., set to `var(--brand-tertiary, #8b5cf6)` to theme info alerts with the portfolio violet accent). |
| `--alert-warning-color` | `#f59e0b` | Accent color override for the `warning` variant. |
| `--alert-error-color` | `#ef4444` | Accent color override for the `error` variant. |

---

## Accessibility

- **Live-Region Semantics (`role="alert"` vs `role="status"`):**
  - `error` and `warning` variants render with **`role="alert"`**, prompting assistive technologies to announce urgent messages assertively as soon as they appear.
  - `info` and `success` variants render with **`role="status"`**, announcing non-urgent feedback politely without interrupting the user's current screen reader announcement.
- **Dismiss Button:** Uses a native `<button type="button">` with `aria-label="Dismiss alert"` for clear screen reader naming and standard keyboard activation (`Enter` / `Space`).
- **Focus Indicator:** Displays a high-contrast `2px solid` `:focus-visible` outline matching the active variant's accent color with a `2px` offset.
- **Decorative Icons:** All inline status and dismiss SVG icons set `aria-hidden="true"` so screen readers convey meaning through the role and text content rather than redundant SVG markup.
- **Reduced Motion:** Honors `@media (prefers-reduced-motion: reduce)` by disabling fade, collapse, and button hover transitions.

---

## Usage Examples

### Vanilla HTML / JS

```html
<!-- Uncontrolled: dismisses itself and emits 'dismiss' -->
<base-alert
  id="deploy-alert"
  variant="success"
  title="Deployment complete"
  message="Your latest build is live on Cloud Run."
  dismissible
>
  <a slot="actions" href="/deployments/latest" style="color: #00dc82;">
    View deployment logs
  </a>
</base-alert>

<!-- Rich slotted body content -->
<base-alert variant="warning" title="Rate limit approaching">
  <p>
    You have used <strong>85%</strong> of your monthly API quota. Consider
    caching frequent requests or upgrading your plan.
  </p>
</base-alert>

<!-- Override info accent with --brand-tertiary -->
<base-alert
  variant="info"
  title="New feature available"
  message="Try the redesigned WebAssembly playground."
  style="--alert-info-color: var(--brand-tertiary, #8b5cf6);"
></base-alert>

<script type="module">
  const alertEl = document.getElementById('deploy-alert');

  alertEl?.addEventListener('dismiss', (event) => {
    const { variant } = event.detail;
    console.log(`Dismissed ${variant} alert`);
  });
</script>
```

### React (JSX / TSX)

Attach a listener to the native `dismiss` custom event with `useEffect` and a `ref`, and control visibility via the `open` attribute/prop:

```tsx
import { useEffect, useRef, useState } from 'react';

type AlertVariant = 'info' | 'success' | 'warning' | 'error';
type BaseAlertDismissEvent = CustomEvent<{ variant: AlertVariant }>;

declare global {
  namespace JSX {
    interface IntrinsicElements {
      'base-alert': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          variant?: AlertVariant;
          title?: string;
          message?: string;
          dismissible?: boolean | string;
          open?: boolean | string;
        },
        HTMLElement
      >;
    }
  }
}

export function ConnectionErrorBanner({ onRetry }: { onRetry: () => void }) {
  const [open, setOpen] = useState(true);
  const alertRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const el = alertRef.current;
    if (!el) return;

    const handleDismiss = (event: Event) => {
      const { variant } = (event as BaseAlertDismissEvent).detail;
      console.log(`User dismissed ${variant} alert`);
      setOpen(false);
    };

    el.addEventListener('dismiss', handleDismiss);
    return () => el.removeEventListener('dismiss', handleDismiss);
  }, []);

  return (
    <base-alert
      ref={alertRef}
      variant="error"
      title="Connection lost"
      dismissible
      open={String(open)}
    >
      <p>Unable to reach the API server. Check your network and try again.</p>
      <div slot="actions">
        <button type="button" onClick={onRetry}>
          Retry now
        </button>
      </div>
    </base-alert>
  );
}
```

### Vue 3 / Nuxt

Configure Vue's compiler to treat `base-*` tags as native custom elements (`isCustomElement: (tag) => tag.startsWith('base-')` in Vite/Nuxt `vue.compilerOptions`), then bind props and listen to `@dismiss`:

```vue
<script setup lang="ts">
import { ref } from 'vue';

type AlertVariant = 'info' | 'success' | 'warning' | 'error';

const isOpen = ref(true);

const onDismiss = (event: Event) => {
  const { variant } = (event as CustomEvent<{ variant: AlertVariant }>).detail;
  console.log(`Dismissed ${variant} alert`);
  isOpen.value = false;
};
</script>

<template>
  <base-alert
    variant="info"
    title="Scheduled maintenance"
    message="The cluster will restart briefly on Sunday at 02:00 UTC."
    dismissible
    :open="isOpen"
    @dismiss="onDismiss"
  >
    <a slot="actions" href="/status">Check status page</a>
  </base-alert>
</template>
```
