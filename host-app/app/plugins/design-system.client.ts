/**
 * Nuxt Client Plugin — Runtime Micro-Frontend Loader
 *
 * Dynamically imports the self-contained Web Components ES bundle from
 * the design-system container URL (configured via NUXT_PUBLIC_DESIGN_SYSTEM_URL).
 * This decouples host-app builds from design-system deployments.
 */
export default defineNuxtPlugin(async () => {
  if (!import.meta.client) return

  const { designSystemUrl } = useRuntimeConfig().public

  if (!designSystemUrl) {
    console.warn('Design System Plugin: NUXT_PUBLIC_DESIGN_SYSTEM_URL is not set.')
    return
  }

  try {
    await import(/* @vite-ignore */ designSystemUrl)
    console.log(`Design System Plugin: Custom Elements registered from ${designSystemUrl}`)
  } catch (error) {
    console.error(`Design System Plugin: Failed to load bundle from ${designSystemUrl}`, error)
  }
})
