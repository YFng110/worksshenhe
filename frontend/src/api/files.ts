import client from './client'

export function uploadFile(file: File) {
  const form = new FormData()
  form.append('file', file)
  return client.post('/api/files/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getFiles(params: Record<string, any>) {
  return client.get('/api/files', { params })
}

export function getFileDetail(id: string) {
  return client.get(`/api/files/${id}`)
}

export function deleteFile(id: string) {
  return client.delete(`/api/files/${id}`)
}
