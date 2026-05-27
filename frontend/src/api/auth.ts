import client from './client'

export function login(username: string, password: string) {
  return client.post('/api/auth/login', { username, password })
}
