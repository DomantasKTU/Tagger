import api from './axios'

export async function getSummary() {
	const response = await api.get('/summary')
	return response.data
}