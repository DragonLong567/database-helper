import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/Home.vue'),
    },
    {
      path: '/connections',
      name: 'connections',
      component: () => import('@/views/ConnectionManage.vue'),
    },
    {
      path: '/explorer/:connectionId?',
      name: 'explorer',
      component: () => import('@/views/DatabaseExplorer.vue'),
    },
  ],
})

export default router