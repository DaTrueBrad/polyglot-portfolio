import { defineCustomElement } from 'vue'
import BaseAccordion from './components/BaseAccordion.ce.vue'
import BaseAlert from './components/BaseAlert.ce.vue'
import BaseAvatar from './components/BaseAvatar.ce.vue'
import BaseBadge from './components/BaseBadge.ce.vue'
import BaseButton from './components/BaseButton.ce.vue'
import BaseCard from './components/BaseCard.ce.vue'
import BaseCheckbox from './components/BaseCheckbox.ce.vue'
import BaseChip from './components/BaseChip.ce.vue'
import BaseInput from './components/BaseInput.ce.vue'
import BaseModal from './components/BaseModal.ce.vue'
import BaseProgress from './components/BaseProgress.ce.vue'
import BaseSelect from './components/BaseSelect.ce.vue'
import BaseSkeleton from './components/BaseSkeleton.ce.vue'
import BaseSlider from './components/BaseSlider.ce.vue'
import BaseTabs from './components/BaseTabs.ce.vue'
import BaseToast from './components/BaseToast.ce.vue'
import BaseToggle from './components/BaseToggle.ce.vue'
import BaseTooltip from './components/BaseTooltip.ce.vue'

const registry = [
  ['base-accordion', defineCustomElement(BaseAccordion)],
  ['base-alert', defineCustomElement(BaseAlert)],
  ['base-avatar', defineCustomElement(BaseAvatar)],
  ['base-badge', defineCustomElement(BaseBadge)],
  ['base-button', defineCustomElement(BaseButton)],
  ['base-card', defineCustomElement(BaseCard)],
  ['base-checkbox', defineCustomElement(BaseCheckbox)],
  ['base-chip', defineCustomElement(BaseChip)],
  ['base-input', defineCustomElement(BaseInput)],
  ['base-modal', defineCustomElement(BaseModal)],
  ['base-progress', defineCustomElement(BaseProgress)],
  ['base-select', defineCustomElement(BaseSelect)],
  ['base-skeleton', defineCustomElement(BaseSkeleton)],
  ['base-slider', defineCustomElement(BaseSlider)],
  ['base-tabs', defineCustomElement(BaseTabs)],
  ['base-toast', defineCustomElement(BaseToast)],
  ['base-toggle', defineCustomElement(BaseToggle)],
  ['base-tooltip', defineCustomElement(BaseTooltip)],
] as const

for (const [tag, element] of registry) {
  if (!customElements.get(tag)) {
    customElements.define(tag, element)
  }
}

export const registeredComponents = registry.map(([tag]) => tag)

console.log(
  `Design System Registry Updated: ${registeredComponents.map((c) => `<${c}>`).join(', ')} ready.`
)
