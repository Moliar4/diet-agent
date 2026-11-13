import { request } from './request'

export function getTodayIot() {
  return request({ url: '/iot/today', method: 'get' })
}

export function syncDevice(data) {
  return request({ url: '/iot/sync', method: 'post', data })
}
