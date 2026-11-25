<script setup>
import { onMounted, ref } from 'vue';
import Header from '@/components/Header.vue';
import Footer from '@/components/Footer.vue';
import { getCollections, getCollectionPosts, getImageUrl } from '@/api/collections';
import { getTags } from '@/api/tags';

const collections = ref([]);
const tags = ref([]);
const collectionsLoading = ref(true);
const collectionsError = ref('');

onMounted(async () => {
    getTags().then((loadedTags) => {
        tags.value = loadedTags.map((tag) => tag.name);
    }).catch(() => {});

    try {
        const loadedCollections = await getCollections();
        collections.value = await Promise.all(
            loadedCollections.map(async (collection) => {
                try {
                    const posts = await getCollectionPosts(collection.id, 1);
                    return { ...collection, firstPost: posts[0] ?? null };
                } catch {
                    return { ...collection, firstPost: null };
                }
            })
        );
    } catch {
        collectionsError.value = 'Could not load collections.';
    } finally {
        collectionsLoading.value = false;
    }
});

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
}

.collection-image {
    display: block;
    width: 100%;
    max-width: 100%;
    aspect-ratio: 4 / 3;
    object-fit: cover;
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

.site-footer {
    min-height: 52px;
    padding: 16px clamp(16px, 4vw, 48px);
    border-top: 1px solid #d9ddd5;
    background: #fff;
    color: #69786f;
    font-size: 12px;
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