import { createRouter, createWebHistory } from 'vue-router'
import { adminGuard } from './admin/guard'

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
    {
      path: '/admin',
      component: () => import('./admin/AdminLayout.vue'),
      redirect: '/admin/produits',
      children: [
        {
          path: 'produits',
          name: 'admin-products',
          component: () => import('./admin/ProductsAdmin.vue'),
        },
        {
          path: 'produits/:id',
          name: 'admin-product',
          component: () => import('./admin/ProductForm.vue'),
        },
        {
          path: 'categories',
          name: 'admin-categories',
          component: () => import('./admin/CategoriesTagsAdmin.vue'),
        },
        {
          path: 'horaires',
          name: 'admin-hours',
          component: () => import('./admin/HoursAdmin.vue'),
        },
        {
          path: 'exceptions',
          name: 'admin-exceptions',
          component: () => import('./admin/ExceptionsAdmin.vue'),
        },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('./views/NotFoundView.vue'),
    },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

// Every /admin page except the login needs a valid session.
router.beforeEach((to) => adminGuard(to))

export default router
