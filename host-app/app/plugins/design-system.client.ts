/**
 * Nuxt Client Plugin
 * 
 * We use the standard ES build now, which contains everything
 * needed to register the components.
 */
export default defineNuxtPlugin(async () => {
  if (process.client) {
    // Importing the self-contained ES build
    await import('../../../projects/design-system/dist/design-system.js')
    
    console.log('Design System Plugin: Custom Elements Registered (Bundled Build).')
  }
})
