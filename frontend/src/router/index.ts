import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: () => import('../views/LoginView.vue') },
    { path: '/dashboard', name: 'Dashboard', component: () => import('../views/DashboardView.vue'), meta: { requiresAuth: true } },
    { path: '/upload', name: 'Upload', component: () => import('../views/UploadView.vue'), meta: { requiresAuth: true } },
    { path: '/files', name: 'Files', component: () => import('../views/FileListView.vue'), meta: { requiresAuth: true } },
    { path: '/review', name: 'Review', component: () => import('../views/ReviewDeskView.vue'), meta: { requiresAuth: true } },
    { path: '/rules', name: 'Rules', component: () => import('../views/RulesView.vue'), meta: { requiresAuth: true } },
    { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
