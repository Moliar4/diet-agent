import axios from 'axios'
import { mockAdapter } from './mock'

const ENV_MOCK = import.meta.env.VITE_USE_MOCK !== 'false'

// 演示模式：登录页可切换，默认跟随 .env；切换后立即生效，无需改构建
export function isMockMode() {
  const saved = localStorage.getItem('diet_use_mock')
  if (saved === 'true') return true
  if (saved === 'false') return false
  return ENV_MOCK
}

export function setMockMode(enabled) {
  localStorage.setItem('diet_use_mock', enabled ? 'true' : 'false')
}

const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000
})

service.interceptors.request.use((config) => {
  const token = localStorage.getItem('diet_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

function unwrap(body) {
  if (body && typeof body === 'object' && 'code' in body) {
    if (body.code === 200) return body.data
    const error = new Error(body.message || '请求失败')
    error.code = body.code
    throw error
  }
  return body
}

// 非 2xx 时后端可能返回 { detail } 或统一结构 { code, message }
function readableError(error) {
  const body = error?.response?.data
  const detail =
    typeof body?.detail === 'string' ? body.detail : body?.message
  if (typeof detail === 'string' && detail.trim()) {
    return new Error(detail)
  }
  if (error?.code === 'ECONNABORTED') {
    return new Error('分析耗时较长，请稍后重试')
  }
  if (!error?.response) {
    return new Error('无法连接后端服务，请确认后端已启动')
  }
  return error
}

export async function request(config) {
  if (isMockMode()) {
    return unwrap(await mockAdapter(config))
  }
  try {
    const body = (await service(config)).data
    return unwrap(body)
  } catch (error) {
    throw readableError(error)
  }
}

export default request
