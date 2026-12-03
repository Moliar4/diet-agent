import { request } from './request'

export function getUserProfile(userId) {
  return request({ url: `/users/${userId}`, method: 'get' })
}

export function updateUserProfile(userId, data) {
  return request({ url: `/users/${userId}`, method: 'put', data })
}

export function previewTarget(data) {
  return request({ url: '/users/target-preview', method: 'post', data })
}

export function getWeightTrend(userId) {
  return request({ url: `/users/${userId}/weight-trend`, method: 'get' })
}

export function getWeatherAdvice(city) {
  return request({
    url: '/weather/sports-advice',
    method: 'get',
    params: city ? { city } : {},
    timeout: 10000
  })
}

export function saveHealthReport(data) {
  return request({ url: '/user/health-report', method: 'post', data })
}

export function uploadHealthReport(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/user/health-report/upload',
    method: 'post',
    data: formData,
    timeout: 60000
  })
}

export function savePreferences(data) {
  return request({ url: '/user/preferences', method: 'post', data })
}
