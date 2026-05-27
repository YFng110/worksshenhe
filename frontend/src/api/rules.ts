import client from './client'

export const rulesApi = {
  list: () => client.get('/api/rules'),
  create: (data: any) => client.post('/api/rules', data),
  update: (id: string, data: any) => client.put(`/api/rules/${id}`, data),
  delete: (id: string) => client.delete(`/api/rules/${id}`),
  toggle: (id: string) => client.patch(`/api/rules/${id}/toggle`),
}

export const ruleGroupsApi = {
  list: () => client.get('/api/rule-groups'),
  create: (data: any) => client.post('/api/rule-groups', data),
  update: (id: string, data: any) => client.put(`/api/rule-groups/${id}`, data),
  delete: (id: string) => client.delete(`/api/rule-groups/${id}`),
}
