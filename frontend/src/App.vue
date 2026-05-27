<script setup lang="ts">
import { useAuthStore } from './stores/auth'
import AppLayout from './components/AppLayout.vue'
</script>

<template>
  <AppLayout v-if="useAuthStore().isLoggedIn" />
  <router-view v-else />
</template>
