import api from './axios'

export async function createPost(collectionId, { title, description, image }) {
	const formData = new FormData()
	formData.append('title', title || '')
	formData.append('description', description || '')
	formData.append('image', image)
	const response = await api.post(`/collections/${collectionId}/posts`, formData, {
		headers: { 'Content-Type': 'multipart/form-data' },
	})
	return response.data
}

export async function getPost(collectionId, postId) {
	const response = await api.get(`/collections/${collectionId}/posts/${postId}`)
	return response.data
}

export async function updatePost(collectionId, postId, { title, description }) {
	const formData = new FormData()
	if (title) formData.append('title', title)
	formData.append('description', description || '')
	const response = await api.patch(
		`/collections/${collectionId}/posts/${postId}`,
		formData,
		{ headers: { 'Content-Type': 'multipart/form-data' } }
	)
	return response.data
}

export async function deletePost(collectionId, postId) {
	await api.delete(`/collections/${collectionId}/posts/${postId}`)
}

export async function getPostTags(collectionId, postId) {
	const response = await api.get(`/collections/${collectionId}/posts/${postId}/tags`)
	return response.data
}

export async function assignPostTag(collectionId, postId, tagId) {
	const response = await api.post(`/collections/${collectionId}/posts/${postId}/tags`, {
		tag_id: tagId,
	})
	return response.data
}

export async function removePostTag(collectionId, postId, tagId) {
	await api.delete(`/collections/${collectionId}/posts/${postId}/tags/${tagId}`)
}