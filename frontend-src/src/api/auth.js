import api from './axios'

export async function login(username, password) {
	const response = await api.post('/auth/login', { username, password })
	return response.data
}

export async function register(username, password) {
	const response = await api.post('/auth/register', { username, password })
	return response.data
}

export async function getSession() {
	const response = await api.get('/auth/session')
	return response.data
}

export async function logout() {
	await api.post('/auth/logout')
}
