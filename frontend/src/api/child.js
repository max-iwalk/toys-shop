import axios from 'axios'

const childApi = axios.create({ baseURL: '/api/child' })
const parentApi = axios.create({ baseURL: '/api/parent' })

// parent 写接口自动带 X-Parent-Token
parentApi.interceptors.request.use((cfg) => {
  const token = localStorage.getItem('parent_token')
  if (token && cfg.method && cfg.method.toUpperCase() !== 'GET') {
    cfg.headers = cfg.headers || {}
    cfg.headers['X-Parent-Token'] = token
  }
  return cfg
})
parentApi.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('parent_token')
    }
    return Promise.reject(err)
  }
)

export const childApi_ = {
  profile: () => childApi.get('/profile').then(r => r.data),
  today: () => childApi.get('/today').then(r => r.data),
  checkin: (habit_id, note, auto_approve = true) =>
    childApi.post('/checkin', { habit_id, note, auto_approve }).then(r => r.data),
  treasures: () => childApi.get('/treasures').then(r => r.data),
  openTreasure: (chest_id) =>
    childApi.post('/treasure/open', { chest_id }).then(r => r.data),
  toys: () => childApi.get('/toys').then(r => r.data),
  toyDetail: (id) => childApi.get(`/toys/${id}`).then(r => r.data),
  redeem: (toy_id) => childApi.post('/redeem', { toy_id }).then(r => r.data),
  redemptions: () => childApi.get('/redemptions').then(r => r.data),
  badges: () => childApi.get('/badges').then(r => r.data),
  streaks: () => childApi.get('/streaks').then(r => r.data),
  stats: () => childApi.get('/stats').then(r => r.data),
}

export const parentApi_ = {
  login: (username, password) =>
    parentApi.post('/login', { username, password }).then(r => r.data),
  habits: () => parentApi.get('/habits').then(r => r.data),
  createHabit: (d) => parentApi.post('/habits', d).then(r => r.data),
  updateHabit: (id, d) => parentApi.put(`/habits/${id}`, d).then(r => r.data),
  deleteHabit: (id) => parentApi.delete(`/habits/${id}`, d).then(r => r.data),
  pending: () => parentApi.get('/pending-checkins').then(r => r.data),
  approve: (cid, approve) => parentApi.post(`/approve/${cid}`, { approve }).then(r => r.data),
  grantTreasure: (child_id) => parentApi.post('/treasure/grant', { child_id }).then(r => r.data),
  aiLogs: () => parentApi.get('/ai-logs').then(r => r.data),
  limitedOffer: (toy_id, child_id) => parentApi.post('/limited/offer', { toy_id, child_id }).then(r => r.data),
  deviceMap: () => parentApi.get('/device-map').then(r => r.data),
  setDeviceMap: (device_id, child_id) => parentApi.put('/device-map', { device_id, child_id }).then(r => r.data),
  children: () => parentApi.get('/children').then(r => r.data),
  createChild: (d) => parentApi.post('/children', d).then(r => r.data),
  settings: () => parentApi.get('/settings').then(r => r.data),
  saveSettings: (d) => parentApi.post('/settings', d).then(r => r.data),
}

export const authHeader = (token) => ({ headers: { 'X-Parent-Token': token } })