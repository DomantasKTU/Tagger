import axios from 'axios'

const api = axios.create({
	baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
	withCredentials: true,
	headers: {
		Accept: 'application/json',
    'Content-Type': 'application/json',
	},
})

let refreshPromise = null
let authGeneration = 0
let refreshFailureGeneration = null

export function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = api.post('/auth/refresh')
      .then((response) => {
        authGeneration += 1
        refreshFailureGeneration = null
        window.dispatchEvent(new CustomEvent('auth:token-refreshed', {
          detail: { expiresIn: response.data.expires_in },
        }))
        return response
      })
      .catch((error) => {
        refreshFailureGeneration = authGeneration
        throw error
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

function isAuthEndpoint(url = '') {
	return /\/auth\/(login|register|refresh)(?:[?#]|$)/.test(url)
}

api.interceptors.request.use(
  (config) => {
	config.authGeneration = authGeneration
    return config
  },
  (error) => Promise.reject(error)
)

api.interceptors.response.use(
  (response) => {
  if (/\/auth\/login(?:[?#]|$)/.test(response.config.url || '')) {
    refreshFailureGeneration = null
  }
  return response
  },
  async (error) => {
  const config = error.config
  if (
    error.response?.status !== 401 ||
    !config ||
    config._retry ||
    isAuthEndpoint(config.url) ||
    refreshFailureGeneration === authGeneration
  ) {
    return Promise.reject(error)
  }

  config._retry = true
  if (config.authGeneration < authGeneration) {
    return api(config)
  }

  try {
    await refreshAccessToken()
    return api(config)
  } catch (refreshError) {
    return Promise.reject(refreshError)
  }
  }
)

export default api
