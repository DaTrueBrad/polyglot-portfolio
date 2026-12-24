# BaseSkeleton (`<base-skeleton>`)

A framework-agnostic, Shadow DOM Web Component that renders accessible loading placeholders while content is being fetched or rendered. It supports multiple geometric variants, multi-line text blocks, semantic theming via CSS custom properties, and a compositor-friendly shimmer animation that respects reduced-motion preferences.

- **Custom Element Tag:** `<base-skeleton>`
- **Source File:** `src/components/BaseSkeleton.ce.vue`

---

## Props / Attributes

When used as a native Custom Element, all props can be passed as HTML attributes (kebab-case/lowercase) or JavaScript properties.

| Prop | Attribute | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `variant` | `variant` | `'text' \| 'circle' \| 'rect' \| 'rounded'` | `'text'` | Controls the default shape, dimensions, and border radius of the placeholder. |
| `width` | `width` | `string` | Variant default | Explicit CSS width applied to the skeleton container (e.g., `'100%'`, `'200px'`, `'48px'`). |
| `height` | `height` | `string` | Variant default | Explicit CSS height applied to each skeleton shape (e.g., `'1rem'`, `'120px'`, `'48px'`). |
| `lines` | `lines` | `number \| string` | `1` | For `variant="text"`, renders `N` stacked lines. String values are parsed to an integer `>= 1`. When `lines > 1`, the final line automatically shortens to `75%` width. |
| `animated` | `animated` | `boolean \| string` | `true` | Enables or disables the shimmer wave animation. Accepts `'false'` or `'0'` as HTML attributes to disable motion. |
| `label` | `label` | `string` | `'Loading...'` | Accessible status text announced to assistive technologies via `aria-label`. Falls back to `'Loading...'` if empty. |

### Variant Default Dimensions

| Variant | Default Width | Default Height | Border Radius | Host Display |
| :--- | :--- | :--- | :--- | :--- |
| `text` | `100%` | `1rem` | `6px` | `block` |
| `circle` | `48px` | `48px` | `50%` | `inline-block` |
| `rect` | `100%` | `120px` | `0` | `block` |
| `rounded` | `100%` | `120px` | `12px` | `block` |

---

## CSS Custom Properties

Override these variables on `:root`, a parent wrapper, or directly on `<base-skeleton>` to theme the component across Shadow DOM boundaries.

| Property | Fallback Value | Purpose |
| :--- | :--- | :--- |
| `--bg-secondary` | `#1e293b` | Base background surface color of the skeleton shape. |
| `--bg-tertiary` | `#334155` | Highlight color used at the peak of the shimmer gradient wave. |
| `--border-color` | `#334155` | Subtle `1px` border framing each skeleton shape. |

### Example: Light Theme Override

```css
.light-theme base-skeleton {
  --bg-secondary: #e2e8f0;
  --bg-tertiary: #f1f5f9;
  --border-color: #cbd5e1;
}
```

---

## Accessibility & Reduced Motion

- **Live Status Semantics:** The outer container exposes `role="status"`, `aria-busy="true"`, and a descriptive `aria-label` (defaulting to `'Loading...'`), informing screen readers that content in this region is loading.
- **Hidden Visual Shapes:** Every decorative skeleton shape carries `aria-hidden="true"` so assistive technologies do not announce empty placeholder elements.
- **Contextual Labels:** For better UX when multiple skeletons appear on screen simultaneously, provide a specific `label` (e.g., `label="Loading user profile"`).
- **Reduced Motion Support:** Under `@media (prefers-reduced-motion: reduce)`, the shimmer pseudo-element animation is disabled and hidden automatically, leaving a calm, static placeholder.
- **Performance:** The shimmer animation runs exclusively on `transform: translateX(...)` via a `::after` pseudo-element, keeping animation frames on the GPU compositor thread without triggering layout or paint recalculations.

---

## Usage Examples

### Vanilla HTML / JS

```html
<!-- Single text line -->
<base-skeleton></base-skeleton>

<!-- Multi-line paragraph (last line is 75% wide) -->
<base-skeleton variant="text" lines="3" label="Loading article summary"></base-skeleton>

<!-- Avatar circle (static, no shimmer) -->
<base-skeleton variant="circle" width="56px" height="56px" animated="false"></base-skeleton>

<!-- Media / image placeholder -->
<base-skeleton variant="rounded" width="100%" height="180px" label="Loading cover image"></base-skeleton>
```

```js
// Programmatic configuration
const skeleton = document.createElement('base-skeleton');
skeleton.variant = 'text';
skeleton.lines = 4;
skeleton.width = '320px';
skeleton.label = 'Loading comments';
document.getElementById('container').appendChild(skeleton);
```

### React (JSX / TSX)

To keep TypeScript happy with the custom element in React, declare `<base-skeleton>` in your global JSX types:

```tsx
// custom-elements.d.ts
import 'react';

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'base-skeleton': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          variant?: 'text' | 'circle' | 'rect' | 'rounded';
          width?: string;
          height?: string;
          lines?: number | string;
          animated?: boolean | string;
          label?: string;
        },
        HTMLElement
      >;
    }
  }
}
```

```tsx
// ArticleCardSkeleton.tsx
export function ArticleCardSkeleton() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxWidth: '380px' }}>
      <base-skeleton variant="rounded" height="180px" label="Loading cover image" />

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <base-skeleton variant="circle" width="40px" height="40px" label="Loading author avatar" />
        <div style={{ flex: 1 }}>
          <base-skeleton variant="text" width="60%" height="0.875rem" label="Loading author name" />
        </div>
      </div>

      <base-skeleton variant="text" lines={3} label="Loading article excerpt" />
    </div>
  );
}
```

### Vue 3 / Nuxt

Configure Vite/Nuxt to recognize `base-*` tags as native Custom Elements so Vue does not warn about unresolved components:

```ts
// vite.config.ts
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig({
  plugins: [
    vue({
      template: {
        compilerOptions: {
          isCustomElement: (tag) => tag.startsWith('base-'),
        },
      },
    }),
  ],
});
```

#### Realistic Card Skeleton Composition

```vue
<script setup lang="ts">
defineProps<{
  loading: boolean;
  title: string;
  author: string;
  excerpt: string;
  imageUrl: string;
}>();
</script>

<template>
  <article class="profile-card">
    <template v-if="loading">
      <base-skeleton variant="rounded" height="180px" label="Loading card banner" />

      <div class="card-header">
        <base-skeleton variant="circle" width="44px" height="44px" label="Loading avatar" />
        <div class="header-text">
          <base-skeleton variant="text" width="55%" height="1rem" label="Loading title" />
          <base-skeleton variant="text" width="35%" height="0.75rem" label="Loading author" />
        </div>
      </div>

      <base-skeleton variant="text" :lines="3" label="Loading description" />
    </template>

    <template v-else>
      <img :src="imageUrl" :alt="title" class="card-banner" />
      <div class="card-header">
        <div class="header-text">
          <h3>{{ title }}</h3>
          <p class="author">{{ author }}</p>
        </div>
      </div>
      <p>{{ excerpt }}</p>
    </template>
  </article>
</template>

<style scoped>
.profile-card {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  max-width: 380px;
  padding: 1rem;
  border-radius: 16px;
  border: 1px solid var(--border-color, #334155);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-text {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  flex: 1;
}

.card-banner {
  width: 100%;
  height: 180px;
  object-fit: cover;
  border-radius: 12px;
}
</style>
```
