import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import './style.css'

// 启用 TV 模式：树莓派接电视，字号/点击区放大。
// 开发期（localhost:3000）保持桌面默认；生产 / TV 切 tv。
const isTv = !location.port || location.port === '5000' ||
  localStorage.getItem('mode') === 'tv'
document.documentElement.setAttribute('data-mode', isTv ? 'tv' : 'desktop')

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')