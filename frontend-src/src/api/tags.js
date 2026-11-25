import api from './axios'

export async function getTags(search = '') {
	const params = search ? { name: search } : {}
	const response = await api.get('/tags', { params })
	return response.data
}

export async function createTag(name) {
	const response = await api.post('/tags', { name })
	return response.data
}