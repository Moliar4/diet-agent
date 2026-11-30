import { request } from './request'

export function analyzeMeal(formData) {
  return request({ url: '/chat/analyze', method: 'post', data: formData, timeout: 120000 })
}

export function logExercise(data) {
  return request({ url: '/chat/exercise-log', method: 'post', data })
}

export function getExercisePresets() {
  return request({ url: '/chat/exercises', method: 'get' })
}
