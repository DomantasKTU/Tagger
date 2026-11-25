<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { createCollection } from '@/api/collections'

const router = useRouter()
const name = ref('')
const description = ref('')
const isPublic = ref(false)
const loading = ref(false)
const errorMessage = ref('')

async function submitCollection() {
    errorMessage.value = ''
    loading.value = true

    try {
        const collection = await createCollection({
            name: name.value.trim(),
            description: description.value.trim() || null,
            is_public: isPublic.value,
        })
        await router.push({ name: 'collection', params: { id: collection.id } })
    } catch (error) {
        errorMessage.value = error.response?.data?.detail || 'Could not create collection.'
    } finally {
        loading.value = false
    }
}
</script>

<template>
    <div class="create-page">
        <Header />
        <main class="create-main">
            <form class="create-form" @submit.prevent="submitCollection">
                <RouterLink to="/" class="back-link">← All collections</RouterLink>
                <h1>Create a collection</h1>

                <label for="collection-name">Name</label>
                <input
                    id="collection-name"
                    v-model="name"
                    name="name"
                    type="text"
                    maxlength="255"
                    autocomplete="off"
                    required
                />

                <label for="collection-description">Description</label>
                <textarea
                    id="collection-description"
                    v-model="description"
                    name="description"
                    rows="5"
                />

                <label class="visibility-control" for="collection-public">
                    <input
                        id="collection-public"
                        v-model="isPublic"
                        name="is_public"
                        type="checkbox"
                    />
                    <span>Make this collection public</span>
                </label>

                <p v-if="errorMessage" class="error-message" role="alert">
                    {{ errorMessage }}
                </p>

                <button type="submit" :disabled="loading || !name.trim()">
                    {{ loading ? 'Creating…' : 'Create collection' }}
                </button>
            </form>
        </main>
        <Footer />
    </div>
</template>

<style scoped>
.create-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.create-main {
    display: grid;
    flex: 1;
    place-items: start center;
    padding: 40px 16px;
}

.create-form {
    display: flex;
    width: min(100%, 560px);
    flex-direction: column;
    gap: 12px;
    padding: 28px;
    border: 1px solid #d9ddd5;
    border-radius: 8px;
    background: #fff;
}

.back-link {
    align-self: flex-start;
    margin-bottom: 4px;
    color: #417b66;
    font-size: 14px;
    font-weight: 600;
    text-decoration: none;
}

.back-link:hover {
    text-decoration: underline;
}

.create-form h1 {
    margin: 0 0 8px;
    font-size: 24px;
}

.create-form > label:not(.visibility-control) {
    color: #52635b;
    font-size: 14px;
    font-weight: 600;
}

.create-form input[type='text'],
.create-form textarea {
    width: 100%;
    min-height: 42px;
    padding: 9px 11px;
    border: 1px solid #cbd2c8;
    border-radius: 6px;
    background: #fff;
    color: #20352d;
    font: inherit;
}

.create-form textarea {
    min-height: 120px;
    resize: vertical;
}

.create-form input:focus,
.create-form textarea:focus {
    border-color: #417b66;
    outline: 2px solid #a8cbbb;
    outline-offset: 1px;
}

.visibility-control {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 6px 0;
    color: #35463f;
    font-size: 14px;
}

.visibility-control input {
    width: 18px;
    height: 18px;
    accent-color: #417b66;
}

.error-message {
    margin: 0;
    color: #a52a2a;
    font-size: 14px;
}

.create-form button {
    min-height: 44px;
    border: 0;
    border-radius: 6px;
    background: #173c32;
    color: #fff;
    font: inherit;
    font-weight: 700;
    cursor: pointer;
}

.create-form button:disabled {
    cursor: wait;
    opacity: 0.65;
}

@media (max-width: 520px) {
    .create-main {
        padding: 24px 12px;
    }

    .create-form {
        padding: 22px 18px;
    }
}
</style>