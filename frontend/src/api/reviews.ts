import client from './client'

export function getReviewQueue(params: Record<string, any>) {
  return client.get('/api/reviews', { params })
}

export function submitReview(fileId: string, verdict: string, comment?: string) {
  return client.post(`/api/reviews/${fileId}`, { verdict, comment })
}
