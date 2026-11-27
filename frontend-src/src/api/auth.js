import { ref } from 'vue'
import api, { refreshAccessToken } from './axios'

const SESSION_CACHE_KEY = 'auth.session'
export const sessionState = ref(null)
let sessionExpiresAt = null
let sessionRequest = null

function readCachedSession() {
	try {
		const cached = JSON.parse(sessionStorage.getItem(SESSION_CACHE_KEY))
		if (cached?.loggedIn === false) return cached
		if (!cached?.user || !Number.isFinite(cached.expiresAt)) return null
		if (cached.expiresAt <= Date.now()) return { expired: true }
		return cached
	} catch {
		return null
	}
}

function writeCachedSession(user, expiresAt) {
	try {
		sessionStorage.setItem(SESSION_CACHE_KEY, JSON.stringify({ loggedIn: true, user, expiresAt }))
	} catch {
		return
	}
}

function cacheLoggedOutSession() {
	sessionState.value = null
	sessionExpiresAt = null
	try {
		sessionStorage.setItem(SESSION_CACHE_KEY, JSON.stringify({ loggedIn: false }))
	} catch {
		return
	}
}

function clearSession() {
	sessionState.value = null
	sessionExpiresAt = null
	try {
		sessionStorage.removeItem(SESSION_CACHE_KEY)
	} catch {
		return
	}
}

window.addEventListener('auth:token-refreshed', (event) => {
	if (!sessionState.value || !Number.isFinite(event.detail?.expiresIn)) return
	sessionExpiresAt = Date.now() + event.detail.expiresIn * 1000
	writeCachedSession(sessionState.value, sessionExpiresAt)
})

async function loadAndCacheSession() {
	const response = await api.get('/auth/session')
	const { expires_in: expiresIn, ...user } = response.data
	sessionExpiresAt = Date.now() + expiresIn * 1000
	sessionState.value = user
	writeCachedSession(user, sessionExpiresAt)
	return user
}

export async function login(username, password) {
	clearSession()
	const response = await api.post('/auth/login', { username, password })
	sessionRequest = null
	await getSession()
	return response.data
}

export async function register(username, password) {
	const response = await api.post('/auth/register', { username, password })
	return response.data
}

export async function getSession() {
	const cached = readCachedSession()
	if (cached?.loggedIn === false) return null
	if (cached && !cached.expired) {
		sessionState.value = cached.user
		sessionExpiresAt = cached.expiresAt
		return cached.user
	}
	if (sessionRequest) return sessionRequest

	const refreshRequired = cached?.expired || (
		sessionExpiresAt !== null && sessionExpiresAt <= Date.now()
	)
	sessionRequest = (async () => {
		try {
			if (refreshRequired) await refreshAccessToken()
			return await loadAndCacheSession()
		} catch (error) {
			if (error.response?.status === 401) cacheLoggedOutSession()
			else clearSession()
			throw error
		}
	})()
	const request = sessionRequest
	try {
		return await request
	} finally {
		if (sessionRequest === request) sessionRequest = null
	}
}

export async function logout() {
	try {
		await api.post('/auth/logout')
	} finally {
		cacheLoggedOutSession()
	}
}
