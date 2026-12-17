import axios from 'axios'

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || '/api'

const api = axios.create({
  baseURL: apiBaseUrl,
  timeout: 20000,
  headers: {
    'Content-Type': 'application/json'
  }
})

export function getCartSessionId() {
  let sid = localStorage.getItem('dks_cart_session')
  if (!sid) {
    sid = 'guest_' + Math.random().toString(36).slice(2) + Date.now().toString(36)
    localStorage.setItem('dks_cart_session', sid)
  }
  return sid
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('dks_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  config.headers['X-Cart-Session'] = getCartSessionId()
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error?.response?.data?.error ||
      error?.response?.data?.message ||
      error?.message ||
      'Something went wrong. Please try again.'
    return Promise.reject({
      status: error?.response?.status || 0,
      message,
      errors: error?.response?.data?.errors || null,
      raw: error
    })
  }
)

export default api
