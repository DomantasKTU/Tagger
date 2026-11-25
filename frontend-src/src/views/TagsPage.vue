<script setup>
import { computed, onMounted, ref } from 'vue'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { getSession } from '@/api/auth'
import { createTag, getTags } from '@/api/tags'

const tags = ref([])
const searchQuery = ref('')
const tagName = ref('')
const isAdmin = ref(false)
const loading = ref(true)
const creating = ref(false)
const errorMessage = ref('')
const createError = ref('')
const createSuccess = ref('')

const filteredTags = computed(() => {
    const query = searchQuery.value.trim().toLocaleLowerCase()
    if (!query) return tags.value
    return tags.value.filter((tag) => tag.name.toLocaleLowerCase().includes(query))
})

onMounted(async () => {
    try {
        const [loadedTags, session] = await Promise.all([
            getTags(),
            getSession().catch(() => null),
        ])
        tags.value = loadedTags
        isAdmin.value = session?.role === 'admin'
    } catch {
        errorMessage.value = 'Could not load tags.'
    } finally {
        loading.value = false
    }
})

async function submitTag() {
    const name = tagName.value.trim()
    if (!name || creating.value) return

    createError.value = ''
    createSuccess.value = ''
    creating.value = true

    try {
        const createdTag = await createTag(name)
        tags.value = [...tags.value, createdTag].sort((first, second) =>
            first.name.localeCompare(second.name)
        )
        tagName.value = ''
        createSuccess.value = `Added "${createdTag.name}".`
    } catch (error) {
        createError.value = error.response?.data?.detail || 'Could not create tag.'
    } finally {
        creating.value = false
    }
}
</script>

<template>
    <div class="tags-page">
        <Header />
        <main class="tags-content" aria-label="Tags">
            <header class="page-heading">
                <h1>Tags</h1>
                <p>Browse the complete tag catalog.</p>
            </header>

            <section v-if="isAdmin" class="create-section" aria-labelledby="create-tag-heading">
                <h2 id="create-tag-heading">Create a tag</h2>
                <form class="create-form" @submit.prevent="submitTag">
                    <label class="visually-hidden" for="tag-name">Tag name</label>
                    <input
                        id="tag-name"
                        v-model="tagName"
                        type="text"
                        maxlength="100"
                        placeholder="Tag name"
                        required
                    />
                    <button type="submit" :disabled="creating || !tagName.trim()">
                        {{ creating ? 'Adding…' : 'Add tag' }}
                    </button>
                </form>
                <p v-if="createError" class="message error-message" role="alert">{{ createError }}</p>
                <p v-else-if="createSuccess" class="message success-message" role="status">{{ createSuccess }}</p>
            </section>

            <label class="search-label" for="tag-search">Find a tag</label>
            <input
                id="tag-search"
                v-model="searchQuery"
                class="search-input"
                type="search"
                placeholder="Search tags"
            />

            <p v-if="loading" class="catalog-status">Loading tags…</p>
            <p v-else-if="errorMessage" class="catalog-status error-message" role="alert">{{ errorMessage }}</p>
            <p v-else-if="filteredTags.length === 0" class="catalog-status">
                {{ tags.length ? 'No tags match your search.' : 'No tags have been created yet.' }}
            </p>
            <ul v-else class="tag-list" aria-label="Available tags">
                <li v-for="tag in filteredTags" :key="tag.id" class="tag-item">{{ tag.name }}</li>
            </ul>
        </main>
        <Footer />
    </div>
</template>

<style scoped>
.tags-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.tags-content {
    width: 100%;
    max-width: 1000px;
    flex: 1;
    align-self: center;
    padding: 36px clamp(16px, 4vw, 48px) 48px;
}

.page-heading h1 {
    margin: 0;
    font-size: 28px;
    line-height: 1.2;
}

.page-heading p {
    margin: 8px 0 24px;
    color: #69786f;
}

.create-section {
    margin-bottom: 28px;
    padding-bottom: 24px;
    border-bottom: 1px solid #d9ddd5;
}

.create-section h2 {
    margin: 0 0 12px;
    font-size: 16px;
}

.create-form {
    display: flex;
    max-width: 560px;
    gap: 8px;
}

.create-form input,
.search-input {
    min-height: 42px;
    padding: 8px 11px;
    border: 1px solid #cbd2c8;
    border-radius: 6px;
    background: #fff;
    color: #20352d;
    font: inherit;
}

.create-form input {
    min-width: 0;
    flex: 1;
}

.create-form input:focus,
.search-input:focus {
    border-color: #417b66;
    outline: 2px solid #a8cbbb;
    outline-offset: 1px;
}

.create-form button {
    flex: 0 0 auto;
    padding: 0 16px;
    border: 0;
    border-radius: 6px;
    background: #173c32;
    color: #fff;
    font: inherit;
    font-weight: 600;
    cursor: pointer;
}

.create-form button:disabled {
    cursor: wait;
    opacity: 0.6;
}

.message {
    margin: 8px 0 0;
    font-size: 13px;
}

.error-message {
    color: #a52a2a;
}

.success-message {
    color: #286047;
}

.search-label {
    display: block;
    margin-bottom: 7px;
    color: #52635b;
    font-size: 13px;
    font-weight: 600;
}

.search-input {
    width: min(100%, 400px);
    margin-bottom: 20px;
}

.tag-list {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin: 0;
    padding: 0;
    list-style: none;
}

.tag-item {
    max-width: 100%;
    padding: 8px 12px;
    border: 1px solid #cbd2c8;
    border-radius: 5px;
    background: #fff;
    color: #35463f;
    overflow-wrap: anywhere;
}

.catalog-status {
    margin: 0;
    color: #69786f;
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

@media (max-width: 520px) {
    .tags-content {
        padding-top: 24px;
    }

    .create-form button {
        padding-inline: 12px;
    }
}
</style>