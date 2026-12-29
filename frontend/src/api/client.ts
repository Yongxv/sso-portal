import axios from 'axios'

/** 统一 API 客户端：带 Cookie、401 自动跳登录页 */
const client = axios.create({
  baseURL: '/api',
  timeout: 20000,
  withCredentials: true
})

client.interceptors.response.use(
  (resp) => resp,
  (error) => {
    const status = error?.response?.status
    if (status === 401 && !location.pathname.startsWith('/login')) {
      location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default client
