import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'highlight.js/styles/github.css'

import App from './App.vue'
import HomeView from './views/HomeView.vue'
import ResearchView from './views/ResearchView.vue'
import HistoryView from './views/HistoryView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView },
  { path: '/research/:taskId', name: 'research', component: ResearchView },
  { path: '/history', name: 'history', component: HistoryView },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.mount('#app')
