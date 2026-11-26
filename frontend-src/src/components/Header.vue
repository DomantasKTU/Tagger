<template>
    <header class="site-header">
        <RouterLink to="/" class="brand" aria-label="Gather home">
            <img src="/original-favicon.svg" width="50" height="50">
            <span>Tagger</span>
        </RouterLink>
        <button
            type="button"
            class="menu-toggle"
            :aria-label="menuOpen ? 'Close navigation menu' : 'Open navigation menu'"
            aria-controls="main-navigation"
            :aria-expanded="menuOpen"
            @click="menuOpen = !menuOpen"
        >
            <span class="menu-line" aria-hidden="true"></span>
            <span class="menu-line" aria-hidden="true"></span>
            <span class="menu-line" aria-hidden="true"></span>
        </button>
        <nav
            id="main-navigation"
            class="main-nav"
            :class="{ 'is-open': menuOpen }"
            aria-label="Main navigation"
            @click="menuOpen = false"
        >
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
const menuOpen = ref(false)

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
    white-space: nowrap;
}

.menu-toggle {
    display: none;
    width: 42px;
    height: 42px;
    flex: 0 0 auto;
    align-content: center;
    justify-items: center;
    gap: 5px;
    padding: 0;
    border: 1px solid #d9ddd5;
    border-radius: 6px;
    background: #fff;
    cursor: pointer;
}

.menu-toggle:focus-visible {
    outline: 2px solid #417b66;
    outline-offset: 2px;
}

.menu-line {
    width: 20px;
    height: 2px;
    border-radius: 2px;
    background: #173c32;
    transition: transform 160ms ease, opacity 160ms ease;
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

@media (max-width: 768px) {
    .site-header {
        flex-wrap: wrap;
        gap: 12px;
        padding-inline: 12px;
    }

    .menu-toggle {
        display: grid;
        margin-left: auto;
    }

    .menu-toggle[aria-expanded='true'] .menu-line:first-child {
        transform: translateY(7px) rotate(45deg);
    }

    .menu-toggle[aria-expanded='true'] .menu-line:nth-child(2) {
        opacity: 0;
    }

    .menu-toggle[aria-expanded='true'] .menu-line:last-child {
        transform: translateY(-7px) rotate(-45deg);
    }

    .main-nav {
        display: none;
        flex: 0 0 100%;
        flex-direction: column;
        align-items: stretch;
        gap: 4px;
        padding-top: 8px;
    }

    .main-nav.is-open {
        display: flex;
    }

    .nav-link,
    .nav-cta {
        width: 100%;
        text-align: left;
    }
}
</style>