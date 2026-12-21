import { defineCustomElement } from 'vue'
import BaseAccordion from './components/BaseAccordion.ce.vue'
import BaseAvatar from './components/BaseAvatar.ce.vue'
import BaseButton from './components/BaseButton.ce.vue'
import BaseCard from './components/BaseCard.ce.vue'
import BaseChip from './components/BaseChip.ce.vue'
import BaseInput from './components/BaseInput.ce.vue'
import BaseModal from './components/BaseModal.ce.vue'
import BaseProgress from './components/BaseProgress.ce.vue'
import BaseTabs from './components/BaseTabs.ce.vue'
import BaseToast from './components/BaseToast.ce.vue'
import BaseToggle from './components/BaseToggle.ce.vue'
import BaseTooltip from './components/BaseTooltip.ce.vue'

// Define elements
const BaseAccordionElement = defineCustomElement(BaseAccordion)
const BaseAvatarElement = defineCustomElement(BaseAvatar)
const BaseButtonElement = defineCustomElement(BaseButton)
const BaseCardElement = defineCustomElement(BaseCard)
const BaseChipElement = defineCustomElement(BaseChip)
const BaseInputElement = defineCustomElement(BaseInput)
const BaseModalElement = defineCustomElement(BaseModal)
const BaseProgressElement = defineCustomElement(BaseProgress)
const BaseTabsElement = defineCustomElement(BaseTabs)
const BaseToastElement = defineCustomElement(BaseToast)
const BaseToggleElement = defineCustomElement(BaseToggle)
const BaseTooltipElement = defineCustomElement(BaseTooltip)

// Register elements
customElements.define('base-accordion', BaseAccordionElement)
customElements.define('base-avatar', BaseAvatarElement)
customElements.define('base-button', BaseButtonElement)
customElements.define('base-card', BaseCardElement)
customElements.define('base-chip', BaseChipElement)
customElements.define('base-input', BaseInputElement)
customElements.define('base-modal', BaseModalElement)
customElements.define('base-progress', BaseProgressElement)
customElements.define('base-tabs', BaseTabsElement)
customElements.define('base-toast', BaseToastElement)
customElements.define('base-toggle', BaseToggleElement)
customElements.define('base-tooltip', BaseTooltipElement)

const components = [
  'base-accordion', 'base-avatar', 'base-button', 'base-card', 
  'base-chip', 'base-input', 'base-modal', 'base-progress', 
  'base-tabs', 'base-toast', 'base-toggle', 'base-tooltip'
];

console.log(`Design System Registry Updated: ${components.map(c => `<${c}>`).join(', ')} ready.`)
