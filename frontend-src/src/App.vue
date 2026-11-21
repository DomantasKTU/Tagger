<script setup>
import { ref } from 'vue'

const message = ref('Hello from Vue!')
const count = ref(0)
</script>

<template>
  <main>
    <h1>{{ message }}</h1>

    <p>Button clicked {{ count }} times</p>

    <button @click="count++">
      Click me
    </button>
  </main>
</template>

<style scoped>
main {
  font-family: sans-serif;
  text-align: center;
  margin-top: 80px;
}

button {
  padding: 10px 20px;
  cursor: pointer;
}
</style>
