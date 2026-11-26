<script setup>
import { nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { getSession } from '@/api/auth'
import {
    deleteCollection,
    getCollection,
    getCollectionPosts,
    getCollectionTags,
    getImageUrl,
    updateCollection,
} from '@/api/collections'
import { createPost } from '@/api/posts'

const route = useRoute()
const router = useRouter()
const collection = ref(null)
const posts = ref([])
const collectionTags = ref([])
const selectedTagId = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const canManage = ref(false)
const editing = ref(false)
const saving = ref(false)
const deleting = ref(false)
const editError = ref('')
const editName = ref('')
const editDescription = ref('')
const editIsPublic = ref(false)
const showCreateForm = ref(false)
const creatingPost = ref(false)
const createPostError = ref('')
const newPostTitle = ref('')
const newPostDescription = ref('')
const newPostImage = ref(null)
const postsPage = ref(1)
const hasNextPostsPage = ref(false)
const postsPageSize = 20
let requestSequence = 0

watch(
    () => route.params.id,
    async (id) => {
        const currentRequest = ++requestSequence
        const collectionId = Number(id)
        const requestedPage = parsePage(route.query.page)
        const requestedTagId = parseTagId(route.query.tag)
        collection.value = null
        posts.value = []
        collectionTags.value = []
        selectedTagId.value = requestedTagId
        postsPage.value = requestedPage
        hasNextPostsPage.value = false
        canManage.value = false
        editing.value = false
        showCreateForm.value = false
        errorMessage.value = ''
        loading.value = true

        if (!Number.isInteger(collectionId) || collectionId < 1) {
            errorMessage.value = 'Collection not found.'
            loading.value = false
            return
        }

        let shouldRestoreScroll = false
        try {
            const loadedCollection = await getCollection(collectionId)
            const session = await getSession().catch(() => null)
            const loadedTags = await getCollectionTags(collectionId).catch(() => [])
            const loadedPostsPage = await getCollectionPosts(
                collectionId,
                postsPageSize + 1,
                (requestedPage - 1) * postsPageSize,
                requestedTagId
            )

            if (currentRequest === requestSequence) {
                collection.value = loadedCollection
                collectionTags.value = loadedTags
                posts.value = loadedPostsPage.slice(0, postsPageSize)
                postsPage.value = loadedPostsPage.length === 0 && requestedPage > 1
                    ? Math.max(1, requestedPage - 1)
                    : requestedPage
                hasNextPostsPage.value = loadedPostsPage.length > postsPageSize
                canManage.value = Boolean(
                    session && (session.role === 'admin' || session.id === loadedCollection.user_id)
                )
                await router.replace({
                    query: {
                        ...route.query,
                        page: postsPage.value === 1 ? undefined : String(postsPage.value),
                        tag: requestedTagId === null ? undefined : String(requestedTagId),
                    },
                })
                shouldRestoreScroll = true
            }
        } catch {
            if (currentRequest === requestSequence) {
                errorMessage.value = 'Could not load this collection.'
            }
        } finally {
            if (currentRequest === requestSequence) {
                loading.value = false
                if (shouldRestoreScroll) {
                    await restorePostsScroll(collectionId, postsPage.value)
                }
            }
        }
    },
    { immediate: true }
)

function parsePage(value) {
    const page = Number(value)
    return Number.isInteger(page) && page > 0 ? page : 1
}

function parseTagId(value) {
    const tagId = Number(value)
    return Number.isInteger(tagId) && tagId > 0 ? tagId : null
}

async function restorePostsScroll(collectionId, page) {
    const scrollKey = `collection:${collectionId}:page:${page}:tag:${selectedTagId.value ?? 'all'}:scroll`
    const savedScroll = sessionStorage.getItem(scrollKey)
    if (savedScroll === null) return

    sessionStorage.removeItem(scrollKey)
    await nextTick()
    window.scrollTo({ top: Number(savedScroll), behavior: 'instant' })
}

function rememberPostsScroll() {
    const scrollKey = `collection:${collection.value.id}:page:${postsPage.value}:tag:${selectedTagId.value ?? 'all'}:scroll`
    sessionStorage.setItem(scrollKey, String(window.scrollY))
}

async function loadPostsPage(page, tagId = selectedTagId.value) {
    if (!collection.value || loading.value || page < 1) return
    if (page > postsPage.value && !hasNextPostsPage.value) return

    selectedTagId.value = tagId
    const currentRequest = ++requestSequence
    loading.value = true
    posts.value = []
    errorMessage.value = ''

    try {
        const loadedPostsPage = await getCollectionPosts(
            collection.value.id,
            postsPageSize + 1,
            (page - 1) * postsPageSize,
            tagId
        )
        if (currentRequest === requestSequence) {
            posts.value = loadedPostsPage.slice(0, postsPageSize)
            hasNextPostsPage.value = loadedPostsPage.length > postsPageSize
            postsPage.value = page
            await router.replace({
                query: {
                    ...route.query,
                    page: page === 1 ? undefined : String(page),
                    tag: tagId === null ? undefined : String(tagId),
                },
            })
        }
    } catch {
        if (currentRequest === requestSequence) {
            errorMessage.value = 'Could not load this collection.'
        }
    } finally {
        if (currentRequest === requestSequence) {
            loading.value = false
        }
    }
}

function onTagFilterChange(event) {
    const tagId = parseTagId(event.target.value)
    loadPostsPage(1, tagId)
}

function beginEditing() {
    editName.value = collection.value.name
    editDescription.value = collection.value.description || ''
    editIsPublic.value = collection.value.is_public
    editError.value = ''
    editing.value = true
}

function cancelEditing() {
    editing.value = false
    editError.value = ''
}

async function saveCollection() {
    const name = editName.value.trim()
    if (!name || saving.value) return

    saving.value = true
    editError.value = ''
    try {
        collection.value = await updateCollection(collection.value.id, {
            name,
            description: editDescription.value.trim() || null,
            is_public: editIsPublic.value,
        })
        editing.value = false
    } catch (error) {
        editError.value = error.response?.data?.detail || 'Could not update collection.'
    } finally {
        saving.value = false
    }
}

async function removeCollection() {
    if (deleting.value || !window.confirm(`Delete "${collection.value.name}" and all its posts? This cannot be undone.`)) {
        return
    }

    deleting.value = true
    editError.value = ''
    try {
        await deleteCollection(collection.value.id)
        await router.push('/')
    } catch (error) {
        editError.value = error.response?.data?.detail || 'Could not delete collection.'
    } finally {
        deleting.value = false
    }
}

function selectPostImage(event) {
    newPostImage.value = event.target.files?.[0] || null
}

async function submitPost() {
    if (!newPostImage.value || creatingPost.value) return

    creatingPost.value = true
    createPostError.value = ''
    try {
        const createdPost = await createPost(collection.value.id, {
            title: newPostTitle.value.trim(),
            description: newPostDescription.value.trim(),
            image: newPostImage.value,
        })
        if (posts.value.length < postsPageSize) {
            if (selectedTagId.value === null) {
                posts.value = [...posts.value, createdPost]
            }
        } else {
            hasNextPostsPage.value = true
        }
        newPostTitle.value = ''
        newPostDescription.value = ''
        newPostImage.value = null
        const imageInput = document.getElementById('new-post-image')
        if (imageInput) imageInput.value = ''
        showCreateForm.value = false
    } catch (error) {
        createPostError.value = error.response?.data?.detail || 'Could not create post.'
    } finally {
        creatingPost.value = false
    }
}
</script>

<template>
    <div class="collection-page">
        <Header />
        <main class="collection-content" aria-label="Collection posts">
            <RouterLink to="/" class="back-link">← All collections</RouterLink>
            <header v-if="collection" class="collection-heading">
                <div>
                    <h1 class="collection-title">{{ collection.name }}</h1>
                    <p class="collection-owner">By {{ collection.owner_username }}</p>
                    <p v-if="collection.description && !editing" class="collection-description">
                        {{ collection.description }}
                    </p>
                </div>
                <div v-if="canManage && !editing" class="collection-actions">
                    <button type="button" class="secondary-button" @click="beginEditing">Edit</button>
                    <button type="button" class="delete-button" :disabled="deleting" @click="removeCollection">
                        {{ deleting ? 'Deleting…' : 'Delete' }}
                    </button>
                </div>
            </header>
            <form v-if="editing" class="edit-form" @submit.prevent="saveCollection">
                <label for="edit-collection-name">Name</label>
                <input id="edit-collection-name" v-model="editName" type="text" maxlength="255" required />
                <label for="edit-collection-description">Description</label>
                <textarea id="edit-collection-description" v-model="editDescription" rows="4" />
                <label class="visibility-control" for="edit-collection-public">
                    <input id="edit-collection-public" v-model="editIsPublic" type="checkbox" />
                    <span>Make this collection public</span>
                </label>
                <p v-if="editError" class="edit-error" role="alert">{{ editError }}</p>
                <div class="collection-actions">
                    <button type="submit" class="primary-button" :disabled="saving || !editName.trim()">
                        {{ saving ? 'Saving…' : 'Save changes' }}
                    </button>
                    <button type="button" class="secondary-button" :disabled="saving" @click="cancelEditing">
                        Cancel
                    </button>
                </div>
            </form>
            <p v-if="editError && !editing" class="edit-error" role="alert">{{ editError }}</p>
            <section v-if="canManage" class="post-create-section" aria-label="Add a post">
                <button
                    v-if="!showCreateForm"
                    type="button"
                    class="primary-button"
                    @click="showCreateForm = true"
                >
                    Add post
                </button>
                <form v-else class="post-form" @submit.prevent="submitPost">
                    <h2>Add a post</h2>
                    <label for="new-post-title">Title</label>
                    <input id="new-post-title" v-model="newPostTitle" type="text" maxlength="255" />
                    <label for="new-post-description">Description</label>
                    <textarea id="new-post-description" v-model="newPostDescription" rows="3" />
                    <label for="new-post-image">Image</label>
                    <input
                        id="new-post-image"
                        type="file"
                        accept="image/png,image/jpeg,image/gif,image/webp"
                        required
                        @change="selectPostImage"
                    />
                    <p class="upload-note">PNG, JPEG, GIF, or WebP. Maximum 10 MB.</p>
                    <p v-if="createPostError" class="edit-error" role="alert">{{ createPostError }}</p>
                    <div class="collection-actions">
                        <button type="submit" class="primary-button" :disabled="creatingPost || !newPostImage">
                            {{ creatingPost ? 'Uploading…' : 'Create post' }}
                        </button>
                        <button
                            type="button"
                            class="secondary-button"
                            :disabled="creatingPost"
                            @click="showCreateForm = false"
                        >
                            Cancel
                        </button>
                    </div>
                </form>
            </section>
            <div v-if="collectionTags.length > 0" class="post-filter">
                <label for="post-tag-filter">Filter by tag</label>
                <select
                    id="post-tag-filter"
                    :value="selectedTagId ?? ''"
                    :disabled="loading"
                    @change="onTagFilterChange"
                >
                    <option value="">All tags</option>
                    <option v-for="tag in collectionTags" :key="tag.id" :value="tag.id">
                        {{ tag.name }}
                    </option>
                </select>
            </div>
            <p v-if="loading" class="collection-status">Loading collection…</p>
            <p v-else-if="errorMessage" class="collection-status" role="alert">{{ errorMessage }}</p>
            <p v-else-if="posts.length === 0" class="collection-status">
                {{ selectedTagId === null ? 'This collection has no posts yet.' : 'No posts match this tag.' }}
            </p>
            <div v-else class="posts-grid">
                <RouterLink
                    v-for="post in posts"
                    :key="post.id"
                    :to="{
                        name: 'post',
                        params: { collectionId: collection.id, postId: post.id },
                        query: {
                            page: postsPage === 1 ? undefined : String(postsPage),
                            tag: selectedTagId === null ? undefined : String(selectedTagId),
                        },
                    }"
                    class="post-item"
                    @click="rememberPostsScroll"
                >
                    <img
                        class="post-image"
                        :src="getImageUrl(post.image_path)"
                        :alt="post.title || 'Collection post'"
                    />
                    <h2 class="post-title">{{ post.title || 'Untitled post' }}</h2>
                    <p v-if="post.description" class="post-description">{{ post.description }}</p>
                </RouterLink>
            </div>
            <nav
                v-if="!loading && !errorMessage && posts.length > 0 && (postsPage > 1 || hasNextPostsPage)"
                class="pagination"
                aria-label="Post pages"
            >
                <button type="button" :disabled="postsPage === 1" @click="loadPostsPage(postsPage - 1)">
                    Previous
                </button>
                <span aria-live="polite">Page {{ postsPage }}</span>
                <button type="button" :disabled="!hasNextPostsPage" @click="loadPostsPage(postsPage + 1)">
                    Next
                </button>
            </nav>
        </main>
        <Footer />
    </div>
</template>

<style scoped>
.collection-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.collection-content {
    width: 100%;
    max-width: 1440px;
    flex: 1;
    align-self: center;
    padding: 28px clamp(16px, 4vw, 48px) 40px;
}

.back-link {
    display: inline-block;
    margin-bottom: 20px;
    color: #417b66;
    font-size: 14px;
    font-weight: 600;
    text-decoration: none;
}

.back-link:hover {
    text-decoration: underline;
}

.collection-title {
    margin: 0;
    color: #20352d;
    font-size: 28px;
    line-height: 1.2;
    overflow-wrap: anywhere;
}

.collection-heading {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 20px;
    margin-bottom: 24px;
}

.collection-description {
    margin: 8px 0 0;
    color: #69786f;
    line-height: 1.5;
    white-space: pre-wrap;
}

.collection-owner {
    margin: 6px 0 0;
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.collection-actions {
    display: flex;
    flex: 0 0 auto;
    flex-wrap: wrap;
    gap: 8px;
}

.primary-button,
.secondary-button,
.delete-button {
    min-height: 38px;
    padding: 8px 12px;
    border: 1px solid transparent;
    border-radius: 6px;
    font: inherit;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
}

.primary-button {
    background: #173c32;
    color: #fff;
}

.secondary-button {
    border-color: #cbd2c8;
    background: #fff;
    color: #35463f;
}

.delete-button {
    border-color: #e2bdb8;
    background: #fff;
    color: #9c3028;
}

.primary-button:disabled,
.secondary-button:disabled,
.delete-button:disabled {
    cursor: wait;
    opacity: 0.6;
}

.edit-form {
    display: flex;
    max-width: 620px;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 24px;
    padding: 18px;
    border: 1px solid #d9ddd5;
    border-radius: 6px;
    background: #fff;
}

.post-create-section {
    margin-bottom: 24px;
}

.post-filter {
    display: flex;
    width: min(100%, 360px);
    align-items: center;
    gap: 12px;
    margin-bottom: 20px;
}

.post-filter label {
    flex: 0 0 auto;
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.post-filter select {
    min-width: 0;
    min-height: 38px;
    flex: 1;
    padding: 7px 10px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    background: #fff;
    color: #20352d;
    font: inherit;
}

.post-form {
    display: flex;
    max-width: 620px;
    flex-direction: column;
    gap: 10px;
    padding: 18px;
    border: 1px solid #d9ddd5;
    border-radius: 6px;
    background: #fff;
}

.post-form h2 {
    margin: 0 0 4px;
    font-size: 17px;
}

.post-form > label {
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.post-form input[type='text'],
.post-form textarea {
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    color: #20352d;
    font: inherit;
}

.post-form textarea {
    resize: vertical;
}

.post-form input[type='file'] {
    max-width: 100%;
    font: inherit;
}

.upload-note {
    margin: -4px 0 2px;
    color: #69786f;
    font-size: 12px;
}

.edit-form > label:not(.visibility-control) {
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.edit-form input[type='text'],
.edit-form textarea {
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    color: #20352d;
    font: inherit;
}

.edit-form textarea {
    resize: vertical;
}

.visibility-control {
    display: flex;
    align-items: center;
    gap: 9px;
    margin: 4px 0;
    font-size: 14px;
}

.visibility-control input {
    width: 18px;
    height: 18px;
    accent-color: #417b66;
}

.edit-error {
    margin: 8px 0;
    color: #a52a2a;
    font-size: 14px;
}

.posts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr));
    gap: 20px;
}

.post-item {
    min-width: 0;
    padding-bottom: 16px;
    border-radius: 6px;
    border-bottom: 1px solid #d9ddd5;
    color: inherit;
    text-decoration: none;
    transition:
        transform 160ms ease,
        box-shadow 160ms ease,
        background-color 160ms ease;
}

.post-item:focus-visible {
    outline: 3px solid #417b66;
    outline-offset: 4px;
}

.post-item:hover,
.post-item:focus-visible {
    transform: translateY(-3px);
    background: #fff;
    box-shadow: 0 8px 18px rgba(23, 60, 50, 0.12);
}

.post-image {
    display: block;
    width: 100%;
    aspect-ratio: 4 / 3;
    border-radius: 6px;
    background: #e9eee6;
    object-fit: contain;
}

.post-title {
    margin: 12px 0 0;
    color: #20352d;
    font-size: 17px;
    line-height: 1.35;
    text-align: center;
    overflow-wrap: anywhere;
}

.post-description {
    margin: 6px 0 0;
    color: #69786f;
    font-size: 14px;
    line-height: 1.5;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
}

.collection-status {
    margin: 0;
    color: #69786f;
}

.pagination {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
    margin-top: 28px;
    color: #52635b;
    font-size: 14px;
}

.pagination button {
    min-height: 38px;
    padding: 8px 12px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    background: #fff;
    color: #35463f;
    font: inherit;
    cursor: pointer;
}

.pagination button:disabled {
    cursor: not-allowed;
    opacity: 0.5;
}

@media (prefers-reduced-motion: reduce) {
    .post-item {
        transition: none;
    }

    .post-item:hover,
    .post-item:focus-visible {
        transform: none;
    }
}

@media (max-width: 600px) {
    .collection-content {
        padding-top: 20px;
    }

    .collection-title {
        font-size: 24px;
    }

    .collection-heading {
        flex-direction: column;
    }
}
</style>
