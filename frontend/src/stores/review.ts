import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useReviewStore = defineStore('review', () => {
  const reviewCount = ref(0)
  return { reviewCount }
})
