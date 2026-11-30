// 侧栏「食谱详情」入口的落点：记住上次打开的食谱，
// 再点进去直接回到那份，而不是每次都从头找。
export const LAST_PLAN_KEY = 'diet_last_plan_id'

export function rememberLastPlan(id) {
  if (id) localStorage.setItem(LAST_PLAN_KEY, String(id))
}

export function readLastPlanId() {
  const raw = localStorage.getItem(LAST_PLAN_KEY)
  const id = Number(raw)
  return Number.isFinite(id) && id > 0 ? id : null
}
