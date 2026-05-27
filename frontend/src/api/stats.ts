import client from './client'

export function getOverview() {
  return client.get('/api/stats/overview')
}

export function getTrends(days: number = 7) {
  return client.get('/api/stats/trends', { params: { days } })
}
