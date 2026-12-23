import '@fontsource/rozha-one/400.css'
import '@fontsource/ysabeau-office/400.css'
import '@fontsource/ysabeau-office/600.css'
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'

createApp(App).use(router).mount('#app')
