import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Home', component: () => import('../views/Home.vue') },
  { path: '/toys', name: 'ToyLibrary', component: () => import('../views/ToyLibrary.vue') },
  { path: '/toy/:id', name: 'Detail', component: () => import('../views/Detail.vue') },
  { path: '/admin', name: 'Admin', component: () => import('../views/Admin.vue') },
  { path: '/admin/add', name: 'ToyAdd', component: () => import('../views/ToyForm.vue') },
  { path: '/admin/edit/:id', name: 'ToyEdit', component: () => import('../views/ToyForm.vue') },
  { path: '/:pathMatch(.*)*', name: 'NotFound', component: () => import('../views/NotFound.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router