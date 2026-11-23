import { createRouter, createWebHistory } from 'vue-router'
import LoginPage from '@/views/LoginPage.vue'
import RegisterPage from '@/views/RegisterPage.vue'
import SummaryPage from '@/views/SummaryPage.vue'
import HomePage from './views/HomePage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'homepage', component: HomePage },
    { path: '/login', name: 'login', component: LoginPage },
    { path: '/register', name: 'register', component: RegisterPage },
    { path: '/summary', name: 'summary', component: SummaryPage },

    
    { path: '/collections/:id', name: 'collection', component: HomePage },
    { path: '/posts/:id', name: 'post', component: HomePage },
    { path: '/tags', name: 'tags', component: HomePage },



    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

export default router