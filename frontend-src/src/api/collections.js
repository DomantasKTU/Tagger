import api from './axios'

export async function getCollections(limit = 50, skip = 0) {
	const response = await api.get('/collections', {
		params: { skip, limit },
	})
	return response.data
}

export async function createCollection(collection) {
	const response = await api.post('/collections', collection)
	return response.data
}

export async function getCollection(collectionId) {
	const response = await api.get(`/collections/${collectionId}`)
	return response.data
}

export async function getCollectionTags(collectionId) {
	const response = await api.get(`/collections/${collectionId}/tags`)
	return response.data
}

export async function updateCollection(collectionId, collection) {
	const response = await api.put(`/collections/${collectionId}`, collection)
	return response.data
}

export async function deleteCollection(collectionId) {
	await api.delete(`/collections/${collectionId}`)
}

export async function getCollectionPosts(collectionId, limit = 50, skip = 0, tagId = null) {
	const response = await api.get(`/collections/${collectionId}/posts`, {
		params: { skip, limit, tag_id: tagId || undefined },
	})
	return response.data
}

export function getImageUrl(imagePath) {
	if (!imagePath) return ''
	if (/^https?:\/\//i.test(imagePath)) return imagePath
	return imagePath
}
