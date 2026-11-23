import api from './axios'

export async function getCollections() {
	const response = await api.get('/collections')
	return response.data
}

export async function getCollectionPosts(collectionId, limit = 1) {
	const response = await api.get(`/collections/${collectionId}/posts`, {
		params: { skip: 0, limit },
	})
	return response.data
}

export function getImageUrl(imagePath) {
	if (!imagePath) return ''
	if (/^https?:\/\//i.test(imagePath)) return imagePath
	return `http://localhost:8000${imagePath}`
}
