import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('./views/HomeView.vue') },
    {
      path: '/produits',
      name: 'products',
      component: () => import('./views/ProductsView.vue'),
    },
    {
      path: '/produits/:slug',
      name: 'product',
      component: () => import('./views/ProductView.vue'),
    },
    {
      path: '/la-maison',
      name: 'maison',
      component: () => import('./views/MaisonView.vue'),
    },
    { path: '/infos', name: 'infos', component: () => import('./views/InfosView.vue') },
    {
      path: '/admin/connexion',
      name: 'admin-login',
      component: () => import('./admin/LoginView.vue'),
    },
    // Guard added in Task 17.
    {
      path: '/admin/:rest(.*)*',
      name: 'admin',
      component: () => import('./admin/AdminLayout.vue'),
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('./views/NotFoundView.vue'),
    },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

export default router
