import { createRouter, createWebHistory } from 'vue-router'
import LoginPage from '@/views/LoginPage.vue'
import RegisterPage from '@/views/RegisterPage.vue'
import SummaryPage from '@/views/SummaryPage.vue'
import HomePage from './views/HomePage.vue'
import CollectionPage from '@/views/CollectionPage.vue'
import PostPage from '@/views/PostPage.vue'
import CreateCollectionPage from '@/views/CreateCollectionPage.vue'
import { getSession } from '@/api/auth'
import TagsPage from '@/views/TagsPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'homepage', component: HomePage },
    { path: '/login', name: 'login', component: LoginPage },
    { path: '/register', name: 'register', component: RegisterPage },
    { path: '/summary', name: 'summary', component: SummaryPage },
    { path: '/collections/create', name: 'create-collection', component: CreateCollectionPage, meta: { requiresAuth: true } },

    
    { path: '/collections/:id', name: 'collection', component: CollectionPage },
    { path: '/collections/:collectionId/posts/:postId', name: 'post', component: PostPage },
    { path: '/tags', name: 'tags', component: TagsPage },



    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth) return true

  try {
    await getSession()
    return true
  } catch {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
})

export default router