import axios from 'axios'

const api = axios.create({
  baseURL: '/api'
})

export function fetchToys(params = {}) {
  return api.get('/toys', { params })
}

export function fetchToy(id) {
  return api.get(`/toys/${id}`)
}

export function fetchCategories() {
  return api.get('/categories')
}

export function createToy(data) {
  return api.post('/toys', data)
}

export function updateToy(id, data) {
  return api.put(`/toys/${id}`, data)
}

export function deleteToy(id) {
  return api.delete(`/toys/${id}`)
}

export function importToys(file) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/toys/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function downloadTemplate() {
  return api.get('/template/download', { responseType: 'blob' })
}

export function fetchStats() {
  return api.get('/stats')
}
