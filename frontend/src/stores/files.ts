import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useFilesStore = defineStore('files', () => {
  const flaggedCount = ref(0)
  return { flaggedCount }
})
