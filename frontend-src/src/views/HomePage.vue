<script setup>
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import Header from '@/components/Header.vue';
import Footer from '@/components/Footer.vue';
import { getSession } from '@/api/auth';
import { getCollections, getCollectionPosts, getImageUrl } from '@/api/collections';
import { getTags } from '@/api/tags';

const route = useRoute();
const router = useRouter();
const collections = ref([]);
const tags = ref([]);
const collectionsLoading = ref(true);
const collectionsError = ref('');
const collectionsPage = ref(1);
const hasNextCollectionsPage = ref(false);
const collectionsPageSize = 20;
let collectionsRequestSequence = 0;

onMounted(async () => {
    getTags().then((loadedTags) => {
        tags.value = loadedTags.map((tag) => tag.name);
    }).catch(() => {});

    await getSession().catch(() => null);
    await loadCollectionsPage(parsePage(route.query.page));
});

function parsePage(value) {
    const page = Number(value);
    return Number.isInteger(page) && page > 0 ? page : 1;
}

async function loadCollectionsPage(page) {
    const requestSequence = ++collectionsRequestSequence;
    collectionsLoading.value = true;
    collectionsError.value = '';

    try {
        const collectionPage = await getCollections(
            collectionsPageSize + 1,
            (page - 1) * collectionsPageSize
        );
        const pageCollections = await Promise.all(
            collectionPage.slice(0, collectionsPageSize).map(async (collection) => {
                try {
                    const posts = await getCollectionPosts(collection.id, 1);
                    return { ...collection, firstPost: posts[0] ?? null };
                } catch {
                    return { ...collection, firstPost: null };
                }
            })
        );
        if (requestSequence === collectionsRequestSequence) {
            collections.value = pageCollections;
            collectionsPage.value = page;
            hasNextCollectionsPage.value = collectionPage.length > collectionsPageSize;
            await router.replace({
                query: { ...route.query, page: page === 1 ? undefined : String(page) },
            });
        }
    } catch {
        if (requestSequence === collectionsRequestSequence) {
            collectionsError.value = 'Could not load collections.';
        }
    } finally {
        if (requestSequence === collectionsRequestSequence) {
            collectionsLoading.value = false;
        }
    }
}

</script>

<template>
    <div class="home-page">
        <Header />
        <div class="workspace">
            <main class="main-area" aria-label="Main content">
                <p v-if="collectionsLoading" class="collections-status">Loading collections…</p>
                <p v-else-if="collectionsError" class="collections-status">{{ collectionsError }}</p>
                <p v-else-if="collections.length === 0" class="collections-status">No collections found.</p>
                <div v-else class="collections-grid">
                    <article
                        v-for="collection in collections"
                        :key="collection.id"
                        class="collection-card"
                    >
                        <RouterLink
                            :to="{ name: 'collection', params: { id: collection.id } }"
                            class="collection-cover-link"
                            :aria-label="`Open ${collection.name} collection`"
                        >
                            <img
                                v-if="collection.firstPost"
                                class="collection-image"
                                :src="getImageUrl(collection.firstPost.image_path)"
                                :alt="collection.firstPost.title || collection.name"
                            />
                            <div v-else class="collection-placeholder">No image</div>
                        </RouterLink>
                        <span class="collection-name">{{ collection.name }}</span>
                    </article>
                </div>
                <nav
                    v-if="!collectionsLoading && !collectionsError && (collectionsPage > 1 || hasNextCollectionsPage)"
                    class="pagination"
                    aria-label="Collection pages"
                >
                    <button
                        type="button"
                        :disabled="collectionsPage === 1"
                        @click="loadCollectionsPage(collectionsPage - 1)"
                    >
                        Previous
                    </button>
                    <span aria-live="polite">Page {{ collectionsPage }}</span>
                    <button
                        type="button"
                        :disabled="!hasNextCollectionsPage"
                        @click="loadCollectionsPage(collectionsPage + 1)"
                    >
                        Next
                    </button>
                </nav>
            </main>
        </div>
        <Footer />
    </div>
</template>

<style scoped>
.home-page {
    display: flex;
    min-height: 100vh;
    flex-direction: column;
    background: #f5f6f1;
    color: #20352d;
}

.workspace {
    display: grid;
    width: 100%;
    max-width: 1440px;
    min-height: 0;
    flex: 1;
    grid-template-columns: minmax(0, 1fr);
    align-self: center;
    padding: 24px clamp(16px, 4vw, 48px);
}

.sidebar {
    padding: 4px 20px 20px 0;
    border-right: 1px solid #d9ddd5;
}

.search-label {
    display: block;
    margin-bottom: 7px;
    color: #52635b;
    font-size: 12px;
    font-weight: 600;
}

.search-input {
    width: 100%;
    min-height: 40px;
    padding: 8px 11px;
    border: 1px solid #cbd2c8;
    border-radius: 6px;
    background: #fff;
    color: #20352d;
    font: inherit;
}

.search-input:focus {
    border-color: #417b66;
    outline: 2px solid #a8cbbb;
    outline-offset: 1px;
}

.sidebar-list {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin: 14px 0 0;
    padding: 0;
    list-style: none;
}

.sidebar-item,
.empty-result {
    padding: 9px 10px;
    border-radius: 5px;
    overflow-wrap: anywhere;
    font-size: 14px;
}

.sidebar-item {
    background: #e9eee6;
}

.empty-result {
    color: #69786f;
}

.main-area {
    min-width: 0;
}

.collections-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 16px;
}

.collection-card {
    display: grid;
    min-height: 120px;
    place-items: center;
    padding: 20px;
    border: 1px solid #d9ddd5;
    border-radius: 8px;
    background: #fff;
    font-weight: 700;
    text-align: center;
    overflow-wrap: anywhere;
    transition:
        transform 160ms ease,
        box-shadow 160ms ease,
        background-color 160ms ease;
}

.collection-card:hover,
.collection-card:focus-within {
    transform: translateY(-3px);
    background: #fff;
    box-shadow: 0 8px 18px rgba(23, 60, 50, 0.12);
}

.collection-image {
    display: block;
    width: 100%;
    max-width: 100%;
    aspect-ratio: 4 / 3;
    object-fit: contain;
    background: #e9eee6;
    border-radius: 4px;
    margin-bottom: 8px;
}

.collection-cover-link {
    display: block;
    width: 100%;
    color: inherit;
}

.collection-cover-link:focus-visible {
    border-radius: 4px;
    outline: 3px solid #417b66;
    outline-offset: 3px;
}

.collection-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 80px;
    aspect-ratio: 4 / 3;
    background: #f0f0f0;
    border-radius: 4px;
    margin-bottom: 8px;
    color: #a0a0a0;
    font-size: 14px;
}

.collection-name {
    display: block;
    font-size: 16px;
    font-weight: 500;
    color: #20352d;
}

.collections-status {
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
    .collection-card {
        transition: none;
    }

    .collection-card:hover,
    .collection-card:focus-within {
        transform: none;
    }
}

@media (max-width: 600px) {
    .workspace {
        padding-block: 18px;
    }

    .main-area {
        min-height: 180px;
    }

    .collections-grid {
        grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    }
}
</style>