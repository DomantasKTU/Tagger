<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { login } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const username = ref('')
const password = ref('')
const errorMessage = ref('')
const loading = ref(false)

async function submitLogin() {
    errorMessage.value = ''
    loading.value = true

    try {
        await login(username.value, password.value)
        const redirect = route.query.redirect
        const destination = typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
            ? redirect
            : '/'
        await router.push(destination)
    } catch (error) {
        errorMessage.value = error.response?.data?.detail || 'Could not log in.'
    } finally {
        loading.value = false
    }
}
</script>

<template>
    <div class="login-page">
        <Header />

        <main class="login-main">
            <form class="login-card" @submit.prevent="submitLogin">
                <h1>Log in</h1>

                <label>
                    Username
                    <input
                        v-model="username"
                        name="username"
                        autocomplete="username"
                        required
                    />
                </label>

                <label>
                    Password
                    <input
                        v-model="password"
                        name="password"
                        type="password"
                        autocomplete="current-password"
                        required
                    />
                </label>

                <p v-if="errorMessage" class="error-message" role="alert">
                    {{ errorMessage }}
                </p>

                <button type="submit" :disabled="loading">
                    {{ loading ? 'Logging in…' : 'Log in' }}
                </button>

                <RouterLink to="/register" class="register-link">
                    Create an account
                </RouterLink>
            </form>
        </main>

        <Footer />
    </div>
</template>

<style scoped>
.login-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.login-main {
    display: grid;
    flex: 1;
    place-items: center;
    padding: 32px 16px;
}

.login-card {
    display: flex;
    width: min(100%, 380px);
    flex-direction: column;
    gap: 16px;
    padding: 28px;
    border: 1px solid #d9ddd5;
    border-radius: 8px;
    background: #fff;
}

.login-card h1 {
    margin: 0 0 4px;
    font-size: 24px;
}

.login-card label {
    display: flex;
    flex-direction: column;
    gap: 7px;
    color: #52635b;
    font-size: 14px;
    font-weight: 600;
}

.login-card input {
    min-height: 42px;
    padding: 8px 11px;
    border: 1px solid #cbd2c8;
    border-radius: 6px;
    background: #fff;
    color: #20352d;
    font: inherit;
}

.login-card input:focus {
    border-color: #417b66;
    outline: 2px solid #a8cbbb;
    outline-offset: 1px;
}

.login-card button {
    min-height: 42px;
    border: 0;
    border-radius: 6px;
    background: #173c32;
    color: #fff;
    font: inherit;
    font-weight: 700;
    cursor: pointer;
}

.login-card button:disabled {
    cursor: wait;
    opacity: 0.65;
}

.error-message {
    margin: 0;
    color: #a52a2a;
    font-size: 14px;
}

.register-link {
    color: #417b66;
    font-size: 14px;
    text-align: center;
}
</style>