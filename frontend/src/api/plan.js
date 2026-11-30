import { request } from './request'

export function generatePlan() {
  // AI 生成一整周食谱耗时较长（1-2 分钟），单独放宽超时
  return request({ url: '/plan/generate', method: 'post', timeout: 180000 })
}

export function getLatestPlan() {
  return request({ url: '/plan/latest', method: 'get' })
}
