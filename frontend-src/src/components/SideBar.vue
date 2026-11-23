<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
    tags: {
        type: Array,
        default: () => []
    }
})

const searchQuery = ref('')

const filteredItems = computed(() => {
    return props.tags.filter(tag =>
        tag.toLowerCase().includes(searchQuery.value.toLowerCase())
    )
})
</script>

<template>
    <aside class="sidebar" aria-label="Browse">
        <label class="search-label" for="sidebar-search">
            Search
        </label>

        <input
            id="sidebar-search"
            v-model="searchQuery"
            class="search-input"
            type="search"
            placeholder="Search"
        />

        <ul class="sidebar-list">
            <li
                v-for="item in filteredItems"
                :key="item"
                class="sidebar-item"
            >
                {{ item }}
            </li>
        </ul>
    </aside>
</template>

<style scoped></style>