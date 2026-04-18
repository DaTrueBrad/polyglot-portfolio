import { defineCustomElement } from 'vue'
import BaseButton from './components/BaseButton.ce.vue'
import BaseInput from './components/BaseInput.ce.vue'
import BaseCard from './components/BaseCard.ce.vue'
import BaseToggle from './components/BaseToggle.ce.vue'

// Define elements
const BaseButtonElement = defineCustomElement(BaseButton)
const BaseInputElement = defineCustomElement(BaseInput)
const BaseCardElement = defineCustomElement(BaseCard)
const BaseToggleElement = defineCustomElement(BaseToggle)

// Register elements
customElements.define('base-button', BaseButtonElement)
customElements.define('base-input', BaseInputElement)
customElements.define('base-card', BaseCardElement)
customElements.define('base-toggle', BaseToggleElement)

console.log('Design System Registry Updated: <base-button>, <base-input>, <base-card>, <base-toggle> ready.')
