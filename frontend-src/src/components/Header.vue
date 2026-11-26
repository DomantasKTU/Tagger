<template>
    <header class="site-header">
        <RouterLink to="/" class="brand" aria-label="Gather home">
            <img src="/original-favicon.svg" width="50" height="50">
            <span>Tagger</span>
        </RouterLink>
        <nav class="main-nav" aria-label="Main navigation">
            <RouterLink v-if="sessionChecked && isAdmin" to="/summary" class="nav-link">Overview</RouterLink>
            <RouterLink to="/tags" class="nav-link">Tags</RouterLink>
            <template v-if="sessionChecked && isLoggedIn">
                <RouterLink to="/collections/create" class="nav-cta create-link">
                    <span aria-hidden="true">+</span> Create collection
                </RouterLink>
                <button type="button" class="nav-cta" @click="handleLogout">Log out</button>
            </template>
            <template v-else-if="sessionChecked">
                <RouterLink to="/login" class="nav-link">Log in</RouterLink>
                <RouterLink to="/register" class="nav-cta">Create account <span aria-hidden="true">↗</span></RouterLink>
            </template>
        </nav>
    </header>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getSession, logout } from '@/api/auth'

defineOptions({ name: 'SiteHeader' })

const router = useRouter()
const isLoggedIn = ref(false)
const isAdmin = ref(false)
const sessionChecked = ref(false)

onMounted(async () => {
    try {
        const session = await getSession()
        isLoggedIn.value = true
        isAdmin.value = session.role === 'admin'
    } catch {
        isLoggedIn.value = false
        isAdmin.value = false
    } finally {
        sessionChecked.value = true
    }
})

async function handleLogout() {
    try {
        await logout()
    } finally {
        isLoggedIn.value = false
        isAdmin.value = false
        sessionChecked.value = true
        await router.push('/login')
    }
}
</script>

<style scoped>
.site-header {
    display: flex;
    min-height: 72px;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
    padding: 12px clamp(16px, 4vw, 48px);
    border-bottom: 1px solid #d9ddd5;
    background: #fff;
}

.brand {
    display: inline-flex;
    flex: 0 0 auto;
    align-items: center;
    gap: 9px;
    color: #173c32;
    font-size: 19px;
    font-weight: 700;
    text-decoration: none;
}

.brand-mark {
    display: grid;
    width: 34px;
    aspect-ratio: 1;
    place-items: center;
    border-radius: 8px;
    background: #d6ef79;
    color: #173c32;
    font-size: 18px;
}

.main-nav {
    display: flex;
    min-width: 0;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    overflow-x: auto;
    white-space: nowrap;
}

.nav-link,
.nav-cta {
    flex: 0 0 auto;
    padding: 9px 14px;
    border-radius: 6px;
    color: #35463f;
    font-size: 14px;
    text-decoration: none;
}

.nav-link:hover {
    background: #f0f3ed;
}

.nav-cta {
    background: #173c32;
    color: #fff;
}

.nav-cta:hover {
    background: #285447;
}

.create-link {
    background: #d6ef79;
    color: #173c32;
}

.create-link:hover {
    background: #c8e45f;
}

button.nav-cta {
    border: 0;
    font: inherit;
    cursor: pointer;
}

@media (max-width: 520px) {
    .site-header {
        gap: 12px;
        padding-inline: 12px;
    }

    .main-nav {
        gap: 2px;
    }

    .nav-link,
    .nav-cta {
        padding-inline: 9px;
    }
}
</style>