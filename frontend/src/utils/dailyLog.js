/**
 * 运动打卡的本地记录。
 * 接口契约暂未提供「查询打卡记录」的接口，前端先用 localStorage 保存当日打卡，
 * 供「每日复盘」页计算运动回补。切换到真实后端后可替换为 GET 接口。
 */

const STORAGE_KEY = 'diet_exercise_logs'
const MEAL_KEY = 'diet_meal_logs'
const MAX_ENTRIES = 60

const pad = (n) => String(n).padStart(2, '0')

export function dateKey(date = new Date()) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

function readList(key) {
  try {
    const raw = localStorage.getItem(key)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function addExerciseLog({ exercise_id, name, duration, calories_burn }) {
  const entry = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    date: dateKey(),
    exercise_id,
    name,
    duration,
    calories_burn: Number(calories_burn) || 0
  }

  const all = readList(STORAGE_KEY)
  all.push(entry)
  localStorage.setItem(STORAGE_KEY, JSON.stringify(all.slice(-MAX_ENTRIES)))
  return entry
}

export function getTodayExerciseLogs() {
  const today = dateKey()
  return readList(STORAGE_KEY).filter((item) => item.date === today)
}

/**
 * 拍照分析成功即记一笔当日额外饮食，与计划三餐相加后用于概览与复盘。
 * `diet_exercise_logs` 之外的记录同样暂存本地。
 */
export function addMealLog({ dish_name, calories, protein, carbs, fat, portion_factor }) {
  const entry = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    date: dateKey(),
    dish_name,
    calories: Number(calories) || 0,
    protein: Number(protein) || 0,
    carbs: Number(carbs) || 0,
    fat: Number(fat) || 0,
    portion_factor
  }

  const all = readList(MEAL_KEY)
  all.push(entry)
  localStorage.setItem(MEAL_KEY, JSON.stringify(all.slice(-MAX_ENTRIES)))
  return entry
}

export function getTodayMealLogs() {
  const today = dateKey()
  return readList(MEAL_KEY).filter((item) => item.date === today)
}
