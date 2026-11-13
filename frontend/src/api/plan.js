import { request } from './request'

export function generatePlan() {
  return request({ url: '/plan/generate', method: 'post' })
}

export function getLatestPlan() {
  return request({ url: '/plan/latest', method: 'get' })
}
