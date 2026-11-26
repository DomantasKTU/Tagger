<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { getSession } from '@/api/auth'
import { getCollection, getImageUrl } from '@/api/collections'
import {
    assignPostTag,
    deletePost,
    getPost,
    getPostTags,
    removePostTag,
    updatePost,
} from '@/api/posts'
import { getTags } from '@/api/tags'

const route = useRoute()
const router = useRouter()
const post = ref(null)
const tags = ref([])
const tagCatalog = ref([])
const selectedTagId = ref('')
const loading = ref(true)
const errorMessage = ref('')
const canManage = ref(false)
const editing = ref(false)
const saving = ref(false)
const deleting = ref(false)
const actionError = ref('')
const editTitle = ref('')
const editDescription = ref('')
const updatingTags = ref(false)
const tagError = ref('')
let requestSequence = 0

const availableTags = computed(() => {
    const assignedIds = new Set(tags.value.map((tag) => tag.id))
    return tagCatalog.value.filter((tag) => !assignedIds.has(tag.id))
})

watch(
    () => [route.params.collectionId, route.params.postId],
    async ([collectionIdParam, postIdParam]) => {
        const currentRequest = ++requestSequence
        const collectionId = Number(collectionIdParam)
        const postId = Number(postIdParam)
        post.value = null
        tags.value = []
        tagCatalog.value = []
        selectedTagId.value = ''
        canManage.value = false
        editing.value = false
        errorMessage.value = ''
        loading.value = true

        if (
            !Number.isInteger(collectionId) || collectionId < 1 ||
            !Number.isInteger(postId) || postId < 1
        ) {
            errorMessage.value = 'Post not found.'
            loading.value = false
            return
        }

        try {
            const [loadedPost, loadedTags, collection, session, loadedTagCatalog] = await Promise.all([
                getPost(collectionId, postId),
                getPostTags(collectionId, postId),
                getCollection(collectionId),
                getSession().catch(() => null),
                getTags(),
            ])

            if (currentRequest === requestSequence) {
                post.value = loadedPost
                tags.value = loadedTags
                tagCatalog.value = loadedTagCatalog
                canManage.value = Boolean(
                    session && (session.role === 'admin' || session.id === collection.user_id)
                )
            }
        } catch {
            if (currentRequest === requestSequence) {
                errorMessage.value = 'Could not load this post.'
            }
        } finally {
            if (currentRequest === requestSequence) {
                loading.value = false
            }
        }
    },
    { immediate: true }
)

function beginEditing() {
    editTitle.value = post.value.title || ''
    editDescription.value = post.value.description || ''
    actionError.value = ''
    editing.value = true
}

function cancelEditing() {
    editing.value = false
    actionError.value = ''
}

async function savePost() {
    if (saving.value) return
    saving.value = true
    actionError.value = ''
    try {
        post.value = await updatePost(route.params.collectionId, post.value.id, {
            title: editTitle.value.trim(),
            description: editDescription.value.trim(),
        })
        editing.value = false
    } catch (error) {
        actionError.value = error.response?.data?.detail || 'Could not update post.'
    } finally {
        saving.value = false
    }
}

async function removePost() {
    if (deleting.value || !window.confirm('Delete this post? This cannot be undone.')) return

    deleting.value = true
    actionError.value = ''
    try {
        await deletePost(route.params.collectionId, post.value.id)
        await router.push({ name: 'collection', params: { id: route.params.collectionId } })
    } catch (error) {
        actionError.value = error.response?.data?.detail || 'Could not delete post.'
    } finally {
        deleting.value = false
    }
}

async function addTagToPost() {
    const tagId = Number(selectedTagId.value)
    if (!tagId || updatingTags.value) return

    updatingTags.value = true
    tagError.value = ''
    try {
        await assignPostTag(route.params.collectionId, post.value.id, tagId)
        const tag = tagCatalog.value.find((item) => item.id === tagId)
        if (tag) tags.value = [...tags.value, tag].sort((first, second) => first.name.localeCompare(second.name))
        selectedTagId.value = ''
    } catch (error) {
        tagError.value = error.response?.data?.detail || 'Could not assign tag.'
    } finally {
        updatingTags.value = false
    }
}

async function removeTagFromPost(tag) {
    if (updatingTags.value) return

    updatingTags.value = true
    tagError.value = ''
    try {
        await removePostTag(route.params.collectionId, post.value.id, tag.id)
        tags.value = tags.value.filter((assignedTag) => assignedTag.id !== tag.id)
    } catch (error) {
        tagError.value = error.response?.data?.detail || 'Could not remove tag.'
    } finally {
        updatingTags.value = false
    }
}
</script>

<template>
    <div class="post-page">
        <Header />
        <main class="post-content" aria-label="Post details">
            <RouterLink
                :to="{
                    name: 'collection',
                    params: { id: route.params.collectionId },
                    query: { page: route.query.page },
                }"
                class="back-link"
            >
                ← Back to collection
            </RouterLink>

            <p v-if="loading" class="post-status">Loading post…</p>
            <p v-else-if="errorMessage" class="post-status" role="alert">{{ errorMessage }}</p>
            <div v-else-if="post" class="post-layout">
                <figure class="post-visual">
                    <img
                        class="post-image"
                        :src="getImageUrl(post.image_path)"
                        :alt="post.title || 'Collection post'"
                    />
                </figure>

                <aside class="post-sidebar" aria-label="Post information">
                    <template v-if="editing">
                        <form class="post-edit-form" @submit.prevent="savePost">
                            <label for="post-title">Title</label>
                            <input id="post-title" v-model="editTitle" type="text" maxlength="255" />
                            <label for="post-description">Description</label>
                            <textarea id="post-description" v-model="editDescription" rows="5" />
                            <p class="edit-note">The image cannot be changed after upload.</p>
                            <p v-if="actionError" class="action-error" role="alert">{{ actionError }}</p>
                            <div class="post-actions">
                                <button type="submit" class="primary-button" :disabled="saving">
                                    {{ saving ? 'Saving…' : 'Save changes' }}
                                </button>
                                <button type="button" class="secondary-button" :disabled="saving" @click="cancelEditing">
                                    Cancel
                                </button>
                            </div>
                        </form>
                    </template>
                    <template v-else>
                        <div class="post-heading">
                            <h1 class="post-title">{{ post.title || 'Untitled post' }}</h1>
                            <div v-if="canManage" class="post-actions">
                                <button type="button" class="secondary-button" @click="beginEditing">Edit</button>
                                <button type="button" class="delete-button" :disabled="deleting" @click="removePost">
                                    {{ deleting ? 'Deleting…' : 'Delete' }}
                                </button>
                            </div>
                        </div>
                        <p v-if="post.description" class="post-description">{{ post.description }}</p>
                        <p v-if="actionError" class="action-error" role="alert">{{ actionError }}</p>
                    </template>
                    <section class="tag-section" aria-labelledby="tags-heading">
                        <h2 id="tags-heading" class="section-title">Tags</h2>
                        <ul v-if="tags.length" class="tag-list">
                            <li v-for="tag in tags" :key="tag.id" class="tag-item">
                                <span>{{ tag.name }}</span>
                                <button
                                    v-if="canManage"
                                    type="button"
                                    class="remove-tag-button"
                                    :disabled="updatingTags"
                                    :aria-label="`Remove ${tag.name} tag`"
                                    @click="removeTagFromPost(tag)"
                                >
                                    ×
                                </button>
                            </li>
                        </ul>
                        <p v-else class="empty-tags">No tags assigned.</p>
                        <form v-if="canManage && availableTags.length" class="tag-form" @submit.prevent="addTagToPost">
                            <label class="visually-hidden" for="assign-post-tag">Assign a tag</label>
                            <select id="assign-post-tag" v-model="selectedTagId" required>
                                <option value="" disabled>Select a tag</option>
                                <option v-for="tag in availableTags" :key="tag.id" :value="tag.id">
                                    {{ tag.name }}
                                </option>
                            </select>
                            <button type="submit" class="secondary-button" :disabled="updatingTags || !selectedTagId">
                                {{ updatingTags ? 'Updating…' : 'Add tag' }}
                            </button>
                        </form>
                        <p v-if="tagError" class="action-error" role="alert">{{ tagError }}</p>
                    </section>
                </aside>
            </div>
        </main>
        <Footer />
    </div>
</template>

<style scoped>
.post-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.post-content {
    width: 100%;
    max-width: 1440px;
    flex: 1;
    align-self: center;
    padding: 24px clamp(16px, 4vw, 48px) 40px;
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

.post-layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(220px, 280px);
    align-items: start;
    gap: clamp(24px, 4vw, 48px);
}

.post-visual {
    display: grid;
    min-width: 0;
    min-height: 320px;
    max-height: min(75vh, 900px);
    max-height: min(75dvh, 900px);
    margin: 0;
    place-items: center;
    overflow: hidden;
    border-radius: 6px;
    background: #e9eee6;
}

.post-image {
    display: block;
    width: 100%;
    max-width: 100%;
    height: auto;
    max-height: min(75vh, 900px);
    max-height: min(75dvh, 900px);
    object-fit: contain;
}

.post-sidebar {
    min-width: 0;
    padding-left: 24px;
    border-left: 1px solid #d9ddd5;
}

.post-title {
    margin: 0;
    color: #20352d;
    font-size: 24px;
    line-height: 1.25;
    overflow-wrap: anywhere;
}

.post-heading {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 14px;
}

.post-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.primary-button,
.secondary-button,
.delete-button {
    min-height: 36px;
    padding: 7px 11px;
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

.post-edit-form {
    display: flex;
    flex-direction: column;
    gap: 9px;
}

.post-edit-form > label {
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.post-edit-form input,
.post-edit-form textarea {
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    color: #20352d;
    font: inherit;
}

.post-edit-form textarea {
    resize: vertical;
}

.edit-note {
    margin: 0;
    color: #69786f;
    font-size: 12px;
}

.action-error {
    margin: 8px 0;
    color: #a52a2a;
    font-size: 14px;
}

.post-description {
    margin: 12px 0 0;
    color: #52635b;
    font-size: 14px;
    line-height: 1.6;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
}

.tag-section {
    margin-top: 28px;
    padding-top: 20px;
    border-top: 1px solid #d9ddd5;
}

.section-title {
    margin: 0 0 12px;
    color: #20352d;
    font-size: 15px;
}

.tag-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 0;
    padding: 0;
    list-style: none;
}

.tag-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    max-width: 100%;
    padding: 6px 10px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    background: #fff;
    color: #35463f;
    font-size: 13px;
    overflow-wrap: anywhere;
}

.remove-tag-button {
    display: inline-grid;
    width: 20px;
    height: 20px;
    flex: 0 0 auto;
    place-items: center;
    padding: 0;
    border: 0;
    border-radius: 3px;
    background: transparent;
    color: #69786f;
    font: inherit;
    line-height: 1;
    cursor: pointer;
}

.remove-tag-button:hover {
    background: #f0f3ed;
    color: #9c3028;
}

.remove-tag-button:disabled {
    cursor: wait;
    opacity: 0.6;
}

.tag-form {
    display: flex;
    gap: 8px;
    margin-top: 14px;
}

.tag-form select {
    min-width: 0;
    min-height: 36px;
    flex: 1;
    padding: 6px 9px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    background: #fff;
    color: #20352d;
    font: inherit;
    font-size: 13px;
}

.tag-form select:focus-visible,
.remove-tag-button:focus-visible {
    outline: 2px solid #417b66;
    outline-offset: 2px;
}

.visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
}

.empty-tags,
.post-status {
    margin: 0;
    color: #69786f;
    font-size: 14px;
}

@media (max-width: 700px) {
    .post-layout {
        grid-template-columns: minmax(0, 1fr);
        gap: 22px;
    }

    .post-visual {
        min-height: 220px;
        max-height: 65vh;
        max-height: 65dvh;
    }

    .post-image {
        max-height: 65vh;
        max-height: 65dvh;
    }

    .post-sidebar {
        padding: 20px 0 0;
        border-top: 1px solid #d9ddd5;
        border-left: 0;
    }
}
</style>