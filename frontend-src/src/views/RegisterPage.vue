<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { register } from '@/api/auth'

const router = useRouter()
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const errorMessage = ref('')
const loading = ref(false)

async function submitRegistration() {
	errorMessage.value = ''
	if (password.value !== confirmPassword.value) {
		errorMessage.value = 'Passwords do not match.'
		return
	}

	loading.value = true
	try {
		await register(username.value.trim(), password.value)
		await router.push({ name: 'login', query: { registered: '1' } })
	} catch (error) {
		errorMessage.value = error.response?.data?.detail || 'Could not create account.'
	} finally {
		loading.value = false
	}
}
</script>

<template>
	<div class="register-page">
		<Header />
		<main class="register-main">
			<form class="register-card" @submit.prevent="submitRegistration">
				<h1>Create account</h1>

				<label>
					Username
					<input
						v-model="username"
						name="username"
						autocomplete="username"
						maxlength="100"
						required
					/>
				</label>

				<label>
					Password
					<input
						v-model="password"
						name="new-password"
						type="password"
						autocomplete="new-password"
						minlength="8"
						maxlength="128"
						required
					/>
					<span class="field-note">Use at least 8 characters.</span>
				</label>

				<label>
					Confirm password
					<input
						v-model="confirmPassword"
						name="confirm-password"
						type="password"
						autocomplete="new-password"
						minlength="8"
						maxlength="128"
						required
					/>
				</label>

				<p v-if="errorMessage" class="error-message" role="alert">
					{{ errorMessage }}
				</p>

				<button type="submit" :disabled="loading">
					{{ loading ? 'Creating account…' : 'Create account' }}
				</button>

				<RouterLink to="/login" class="login-link">
					Already have an account? Log in
				</RouterLink>
			</form>
		</main>
		<Footer />
	</div>
</template>

<style scoped>
.register-page {
	display: flex;
	min-height: 100vh;
	flex-direction: column;
	background: #f5f6f1;
	color: #20352d;
}

.register-main {
	display: grid;
	flex: 1;
	place-items: center;
	padding: 32px 16px;
}

.register-card {
	display: flex;
	width: min(100%, 380px);
	flex-direction: column;
	gap: 16px;
	padding: 28px;
	border: 1px solid #d9ddd5;
	border-radius: 8px;
	background: #fff;
}

.register-card h1 {
	margin: 0 0 4px;
	font-size: 24px;
}

.register-card label {
	display: flex;
	flex-direction: column;
	gap: 7px;
	color: #52635b;
	font-size: 14px;
	font-weight: 600;
}

.register-card input {
	min-height: 42px;
	padding: 8px 11px;
	border: 1px solid #cbd2c8;
	border-radius: 6px;
	background: #fff;
	color: #20352d;
	font: inherit;
}

.register-card input:focus {
	border-color: #417b66;
	outline: 2px solid #a8cbbb;
	outline-offset: 1px;
}

.field-note {
	color: #69786f;
	font-size: 12px;
	font-weight: 400;
}

.register-card button {
	min-height: 42px;
	border: 0;
	border-radius: 6px;
	background: #173c32;
	color: #fff;
	font: inherit;
	font-weight: 700;
	cursor: pointer;
}

.register-card button:disabled {
	cursor: wait;
	opacity: 0.65;
}

.error-message {
	margin: 0;
	color: #a52a2a;
	font-size: 14px;
}

.login-link {
	color: #417b66;
	font-size: 14px;
	text-align: center;
}
</style>