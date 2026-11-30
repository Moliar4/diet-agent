import request from './request'

// 对应 10.pdf 中的用户 / 体征 / 偏好 / 食谱 / Agent 接口
export function getUser(userId) {
  return request({ url: `/users/${userId}`, method: 'get' })
}

export function getHealthReport(userId) {
  return request({ url: `/health/${userId}`, method: 'get' })
}

export function getPreferences(userId) {
  return request({ url: `/preferences/${userId}`, method: 'get' })
}

export function getMealPlans(userId) {
  return request({ url: `/meal-plans/${userId}`, method: 'get' })
}

export function getMealPlanDetail(planId) {
  return request({ url: `/meal-plans/detail/${planId}`, method: 'get' })
}

export function deleteMealPlan(planId) {
  return request({ url: `/meal-plans/detail/${planId}`, method: 'delete' })
}

export function generateMealPlan(userId, planName = '') {
  return request({
    url: `/meal-plans/generate/${userId}`,
    method: 'post',
    timeout: 120000,
    data: planName ? { plan_name: planName } : {}
  })
}

export function agentChat(userId, message) {
  return request({
    url: `/agent/chat/${userId}`,
    method: 'post',
    timeout: 120000,
    data: { message }
  })
}

export function agentAnalyze(userId) {
  return request({ url: `/agent/analyze/${userId}`, method: 'post', timeout: 120000 })
}
