/**
 * 内置 Mock 数据层
 * 后端未就绪时，按 docs/api_contract.md 返回模拟数据。
 * 在 .env 中设置 VITE_USE_MOCK=false 即可切换到真实后端。
 */

const TARGET_CALORIES = 1400

const delay = (ms = 420) => new Promise((resolve) => setTimeout(resolve, ms))

const ok = (data = null, message = 'success') => ({ code: 200, message, data })
const fail = (message, code = 400) => ({ code, message, data: null })

const pad = (n) => String(n).padStart(2, '0')
const formatDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const formatDateTime = (d) =>
  `${formatDate(d)} ${pad(d.getHours())}:${pad(d.getMinutes())}:00`

// 后端时间字段是 UTC naive，Mock 生成的 created_at 也必须用 UTC，
// 否则前端按 UTC 解析后会多出 8 小时，出现“未来时间”。
const utcDateTime = (d = new Date()) =>
  d.toISOString().slice(0, 19).replace('T', ' ')

function mondayOfThisWeek() {
  const d = new Date()
  const offset = (d.getDay() + 6) % 7
  d.setDate(d.getDate() - offset)
  return formatDate(d)
}

const meal = (meal_type, dish_name, calories, protein, carbs, fat) => ({
  meal_type,
  dish_name,
  calories,
  protein,
  carbs,
  fat
})

const WEEK_DAYS = [
  {
    day: '周一',
    meals: [
      meal('早餐', '全麦三明治 + 无糖豆浆', 310, 16, 44, 8),
      meal('午餐', '番茄牛腩 + 杂粮饭', 560, 34, 62, 16),
      meal('晚餐', '豆腐菌菇汤 + 凉拌菠菜', 350, 22, 30, 14)
    ]
  },
  {
    day: '周二',
    meals: [
      meal('早餐', '小米粥 + 水煮蛋', 300, 18, 38, 9),
      meal('午餐', '宫保鸡丁 + 藜麦饭', 540, 32, 58, 18),
      meal('晚餐', '豆腐菌菇汤 + 凉拌菠菜', 410, 22, 30, 20)
    ]
  },
  {
    day: '周三',
    meals: [
      meal('早餐', '燕麦牛奶 + 水煮蛋', 330, 19, 42, 9),
      meal('午餐', '清蒸鸡腿 + 糙米饭', 580, 40, 60, 16),
      meal('晚餐', '香煎鸡胸 + 时蔬', 420, 38, 22, 18)
    ]
  },
  {
    day: '周四',
    meals: [
      meal('早餐', '全麦吐司 + 无糖酸奶', 340, 18, 46, 9),
      meal('午餐', '小炒黄牛肉 + 米饭', 580, 36, 64, 18),
      meal('晚餐', '香菇豆腐煲 + 青菜', 360, 24, 32, 14)
    ]
  },
  {
    day: '周五',
    meals: [
      meal('早餐', '燕麦牛奶 + 水煮蛋', 320, 18, 42, 9),
      meal('午餐', '番茄牛腩 + 杂粮饭', 560, 34, 62, 16),
      meal('晚餐', '豆腐菌菇汤 + 凉拌菠菜', 350, 22, 30, 14)
    ]
  },
  {
    day: '周六',
    meals: [
      meal('早餐', '菜肉包 + 无糖豆浆', 360, 16, 50, 10),
      meal('午餐', '清蒸鸡腿 + 糙米饭', 520, 38, 55, 14),
      meal('晚餐', '鸡胸肉沙拉', 400, 36, 24, 14)
    ]
  },
  {
    day: '周日',
    meals: [
      meal('早餐', '燕麦水果碗', 350, 12, 58, 8),
      meal('午餐', '番茄炒蛋 + 米饭', 600, 26, 70, 20),
      meal('晚餐', '菌菇豆腐煲', 390, 28, 32, 16)
    ]
  }
]

const NUTRITION_GOALS = {
  daily_calories: 1400,
  protein_g: 81,
  carbs_g: 181,
  fat_g: 39
}

const SHOPPING_LIST = [
  {
    category: '主食',
    items: [
      { name: '燕麦片', amount: '约 4 份' },
      { name: '糙米 / 杂粮米', amount: '约 6 份' },
      { name: '全麦面包', amount: '约 3 份' }
    ]
  },
  {
    category: '蛋白质',
    items: [
      { name: '鸡胸肉', amount: '约 5 份' },
      { name: '鸡蛋', amount: '约 7 份' },
      { name: '豆腐', amount: '约 4 份' }
    ]
  },
  {
    category: '蔬菜',
    items: [
      { name: '西兰花', amount: '约 4 份' },
      { name: '菠菜 / 油麦菜', amount: '约 5 份' },
      { name: '菌菇', amount: '约 3 份' }
    ]
  },
  {
    category: '其他',
    items: [
      { name: '无糖酸奶', amount: '约 3 份' },
      { name: '混合坚果', amount: '约 2 份' }
    ]
  }
]

const OPTION_POOL = {
  早餐: [
    '燕麦牛奶 + 水煮蛋',
    '全麦三明治 + 无糖豆浆',
    '紫薯 + 无糖酸奶 + 坚果',
    '小米粥 + 水煮蛋 + 凉拌菠菜',
    '鸡蛋蔬菜饼 + 牛奶'
  ],
  午餐: [
    '清蒸鸡腿 + 糙米饭',
    '少油麻婆豆腐 + 杂粮饭',
    '宫保鸡丁（少油）+ 藜麦饭',
    '番茄牛腩 + 杂粮饭',
    '香菇滑鸡 + 糙米饭'
  ],
  晚餐: [
    '豆腐菌菇汤 + 凉拌菠菜',
    '香煎鸡胸 + 时蔬',
    '香菇豆腐煲 + 青菜',
    '冬瓜丸子汤 + 杂粮饭',
    '鸡胸肉沙拉'
  ]
}

function buildOptions(meal) {
  const pool = OPTION_POOL[meal.meal_type] || []
  const names = [meal.dish_name, ...pool.filter((name) => name !== meal.dish_name)]
  return names.slice(0, 3).map((name, index) => ({
    dish_name: name,
    calories:
      index === 0 ? meal.calories : Math.max(180, meal.calories + (index === 1 ? -35 : 45)),
    protein: Math.max(6, meal.protein + (index === 0 ? 0 : index === 1 ? -2 : 3)),
    carbs: Math.max(8, meal.carbs + (index === 0 ? 0 : index === 1 ? -6 : 7)),
    fat: Math.max(3, meal.fat + (index === 0 ? 0 : index === 1 ? -3 : 4)),
    tags: index === 0 ? ['推荐'] : index === 1 ? ['清淡'] : ['加量']
  }))
}

function buildPlanDetail(id, title, issues, summary, createdAt) {
  return {
    id,
    title,
    health_summary: { issues, summary },
    nutrition_goals: { ...NUTRITION_GOALS },
    days: WEEK_DAYS.map((day) => ({
      day: day.day,
      meals: day.meals.map((meal) => ({
        meal_type: meal.meal_type,
        options: buildOptions(meal)
      }))
    })),
    shopping_list: SHOPPING_LIST.map((group) => ({
      category: group.category,
      items: group.items.map((item) => ({ ...item }))
    })),
    created_at: createdAt
  }
}

const state = {
  plan: {
    plan_id: 101,
    week_start: mondayOfThisWeek(),
    summary:
      '本周目标热量 1,400 kcal/天，高蛋白低 GI、少油少盐；晚餐以鱼虾与蔬菜为主，川湘菜做少油版。',
    target_calories: TARGET_CALORIES,
    days: WEEK_DAYS
  },
  plans: []
}

state.plans = [
  buildPlanDetail(
    101,
    'AI 智能周食谱',
    ['高血糖', '高尿酸'],
    '结合最近一次体检，已规避高嘌呤海鲜，并优先低 GI 主食与少油做法。',
    '2026-11-10 09:30:00'
  ),
  buildPlanDetail(
    100,
    '轻盈控糖周计划',
    ['高血糖', '高胆固醇'],
    '以低 GI 主食和清蒸白灼为主，适合工作日带饭。',
    '2026-11-03 20:15:00'
  )
]

function todayIndex() {
  return (new Date().getDay() + 6) % 7
}

function todayMeals() {
  return state.plan.days[todayIndex()].meals
}

function todayConsumed() {
  return todayMeals().reduce((sum, m) => sum + m.calories, 0)
}

const DISHES = [
  { name: '红烧肉', kcal: 500, protein: 15, carbs: 10, fat: 45 },
  { name: '麻婆豆腐', kcal: 320, protein: 18, carbs: 12, fat: 22 },
  { name: '清蒸鲈鱼', kcal: 260, protein: 32, carbs: 4, fat: 13 },
  { name: '番茄炒蛋', kcal: 240, protein: 14, carbs: 10, fat: 16 },
  { name: '火锅（单人份）', kcal: 820, protein: 30, carbs: 40, fat: 58 },
  { name: '鸡胸肉沙拉', kcal: 280, protein: 30, carbs: 18, fat: 9 }
]

let dishCursor = 0

function pickDish(text) {
  if (/火锅/.test(text)) return DISHES[4]
  if (/鱼/.test(text)) return DISHES[2]
  if (/沙拉|轻食/.test(text)) return DISHES[5]
  if (/豆腐/.test(text)) return DISHES[1]
  if (/蛋/.test(text)) return DISHES[3]
  if (/肉|五花|红烧/.test(text)) return DISHES[0]
  const dish = DISHES[dishCursor % DISHES.length]
  dishCursor += 1
  return dish
}

function analyze(config) {
  let text = ''
  let portion = 1

  if (config.data instanceof FormData) {
    text = String(config.data.get('text') || '')
    portion = Number(config.data.get('portion_factor')) || 1
  }

  if (portion <= 0) portion = 1

  const dish = pickDish(text)
  let adjustment = 0
  if (/油|炸|煎|辣/.test(text)) adjustment += 40
  if (/少油|清淡|沙拉/.test(text)) adjustment -= 30

  const baseCalories = dish.kcal
  const finalCalories = Math.max(50, Math.round(baseCalories * portion) + adjustment)
  const macros = {
    protein: Math.round(dish.protein * portion),
    carbs: Math.round(dish.carbs * portion),
    fat: Math.round(dish.fat * portion)
  }

  const consumed = todayConsumed()
  const remaining = Math.max(0, TARGET_CALORIES - consumed)
  const isOver = consumed + finalCalories > TARGET_CALORIES

  const agentReply = isOver
    ? `这顿${dish.name}约 ${finalCalories} kcal，今天只剩 ${remaining} kcal 额度啦。别焦虑，选一项运动把额度换回来就好。`
    : `这顿${dish.name}约 ${finalCalories} kcal，还在今日预算内，继续保持。`

  const exercises = isOver
    ? [
        { id: 1, name: '慢跑', duration: '30分钟', calories_burn: 200 },
        { id: 3, name: '快走', duration: '40分钟', calories_burn: 150 }
      ]
    : []

  return ok(
    {
      recognized_dish: dish.name,
      base_calories: baseCalories,
      final_calories: finalCalories,
      macros,
      is_over_budget: isOver,
      agent_reply: agentReply,
      exercise_recommendations: exercises
    },
    '分析完成'
  )
}

const MOCK_USER = {
  id: 1,
  username: 'demo',
  email: 'demo@example.com',
  gender: '女',
  age: 29,
  height_cm: 165,
  weight_kg: 62,
  target_weight_kg: 58,
  goal_type: 'lose',
  training_intensity: 'medium',
  activity_level: 'light',
  target_date: '2027-03-01',
  health_goals: ['控糖'],
  bmi: 22.8
}

function mockTargetPlan(user) {
  const weight = Number(user.weight_kg || 65)
  const height = Number(user.height_cm || 170)
  const age = Number(user.age || 30)
  const male = String(user.gender || '').includes('男') || user.gender === 'male'
  const factors = { sedentary: 1.2, light: 1.375, moderate: 1.55, high: 1.725 }
  const trainingFactors = { low: 1.375, medium: 1.55, high: 1.725 }
  const goalType = user.goal_type || (Number(user.target_weight_kg || weight) < weight ? 'lose' : 'maintain')
  const intensity = user.training_intensity || 'medium'
  const factor = goalType === 'gain_muscle'
    ? (trainingFactors[intensity] || 1.55)
    : (factors[user.activity_level] || 1.375)
  const bmr = 10 * weight + 6.25 * height - 5 * age + (male ? 5 : -161)
  const tdee = bmr * factor
  const targetWeight = Number(user.target_weight_kg || weight)
  const today = new Date()
  const goalDate = user.target_date ? new Date(`${user.target_date}T00:00:00`) : new Date(today.getTime() + 84 * 864e5)
  const days = Math.max(1, Math.round((goalDate - today) / 864e5))
  const diff = targetWeight - weight
  let required = 0
  let deficit = 0
  let surplus = 0
  let cap = 0
  if (goalType === 'lose' && diff < 0) {
    required = (-diff * 7700) / days
    cap = Math.min(750, 0.01 * weight * 7700 / 7)
    deficit = Math.min(required, cap)
  } else if (goalType === 'gain_muscle' && diff > 0) {
    required = (diff * 7700) / days
    cap = ({ low: 150, medium: 250, high: 350 })[intensity] || 250
    surplus = Math.min(required, cap)
  } else if (goalType === 'gain_weight' && diff > 0) {
    required = (diff * 7700) / days
    cap = 500
    surplus = Math.min(required, cap)
  }
  const floor = male ? 1500 : 1200
  let intake = tdee
  if (goalType === 'lose') intake = Math.max(Math.max(floor, bmr), tdee - deficit)
  else if (goalType === 'gain_muscle' || goalType === 'gain_weight') intake = tdee + surplus
  const daily = Math.max(50, Math.round(intake / 50) * 50)
  deficit = Math.max(0, tdee - daily)
  surplus = Math.max(0, daily - tdee)
  const weekly = (surplus - deficit) * 7 / 7700
  const needDays = Math.abs(diff) > 0.1 && Math.abs(surplus - deficit) > 0
    ? (Math.abs(diff) * 7700) / Math.abs(surplus - deficit)
    : 0
  const projected = new Date(today.getTime() + needDays * 864e5)
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  const proteinRate = goalType === 'gain_muscle'
    ? ({ low: 1.6, medium: 1.8, high: 2.0 })[intensity] || 1.8
    : goalType === 'gain_weight' ? 1.6 : 1.3
  const protein = Math.min(Math.round(weight * proteinRate), Math.round(weight * 2.2))
  return {
    daily_calories: daily,
    bmr: Math.round(bmr), tdee: Math.round(tdee),
    goal_type: goalType,
    goal_label: ({ lose: '减脂', maintain: '维持体重', gain_muscle: '增肌', gain_weight: '增重' })[goalType] || '减脂',
    training_intensity: goalType === 'gain_muscle' ? intensity : null,
    activity_level: user.activity_level || 'light',
    activity_label: goalType === 'gain_muscle' ? `增肌 · ${intensity}` : (({ sedentary: '久坐', light: '轻活动', moderate: '中等活动', high: '高活动' })[user.activity_level] || '轻活动'),
    required_deficit: goalType === 'lose' ? Math.round(required) : 0,
    deficit: Math.round(deficit),
    required_surplus: goalType.startsWith('gain') ? Math.round(required) : 0,
    surplus: Math.round(surplus),
    weekly_change_kg: Math.round(weekly * 100) / 100,
    weekly_loss_kg: Math.round(Math.max(0, -weekly) * 100) / 100,
    protein_g: protein,
    projected_date: iso(projected), target_date: iso(goalDate),
    floor_applied: goalType === 'lose' && tdee - deficit < Math.max(floor, bmr),
    capped: required > (deficit + surplus) + 1
  }
}

function mockUserPayload() {
  return { ...MOCK_USER, target_plan: mockTargetPlan(MOCK_USER) }
}

const MOCK_REPORT = {
  id: 1,
  user_id: 1,
  report_name: '2026 年度体检',
  fasting_glucose: 6.3,
  postprandial_glucose: 8.6,
  total_cholesterol: 5.6,
  triglycerides: 1.9,
  hdl_cholesterol: 1.3,
  ldl_cholesterol: 3.6,
  systolic_bp: 138,
  diastolic_bp: 88,
  uric_acid: 445,
  hemoglobin: 128,
  notes: '空腹血糖、尿酸和胆固醇略高，建议清淡饮食并复查。',
  created_at: '2026-11-01T09:00:00'
}

const MOCK_PREFERENCES = {
  preferred_flavors: ['微辣', '清淡'],
  disliked_foods: ['香菜'],
  preferred_cuisines: ['川菜', '粤菜'],
  allergies: ['花生'],
  cooking_time_limit: 45,
  difficulty_preference: 'easy',
  budget_level: 'medium',
  meal_count: 3,
  knee_injury: true
}

const MOCK_ANALYSIS = `根据你最近一次体检：空腹血糖 6.3 mmol/L；总胆固醇 5.6 mmol/L；收缩压 138/88 mmHg；尿酸 445 μmol/L。

需要重点关注：高血糖、餐后血糖偏高、高胆固醇、高尿酸。

• 高血糖：主食换成燕麦、糙米、藜麦等低 GI 食物，先吃菜和蛋白质再吃主食。
• 餐后血糖偏高：控制单餐主食量，避免甜饮料和精制点心，饭后散步 15 分钟。
• 高胆固醇：减少肥肉、油炸和动物油，增加燕麦、豆类、深海鱼和蔬菜。
• 高尿酸：限制内脏、浓汤、虾蟹和啤酒，每天饮水 2000 毫升以上。

指标明显异常时请及时就医，饮食建议只作为辅助。`

const AGENT_SOURCES = ['低 GI 饮食原则', 'DASH 饮食与限盐', '高尿酸饮食建议']

function mockAgentReply(message) {
  const text = String(message || '')
  if (text.includes('血压')) {
    return {
      reply:
        '高血压人群的饮食重点是限盐和增加钾、钙、镁的摄入。\n\n' +
        '• 每天食盐不超过 5 克，少碰腌菜、火腿和重口味酱料；\n' +
        '• 多吃新鲜蔬菜、低脂奶、豆制品，适量香蕉、菠菜等富钾食物；\n' +
        '• 川湘菜可以做少油少盐版。\n\n以上为饮食辅助建议，具体诊疗请遵医嘱。',
      sources: ['DASH 饮食与限盐']
    }
  }
  if (text.includes('尿酸') || text.includes('痛风')) {
    return {
      reply:
        '高尿酸人群要同时管住“嘌呤”和“果糖”。\n\n' +
        '• 少吃动物内脏、浓肉汤、沙丁鱼、虾蟹；\n' +
        '• 不喝啤酒和含糖饮料，每天饮水 2000 毫升以上；\n' +
        '• 蛋白质优先选鸡蛋、牛奶、豆腐。\n\n以上为饮食辅助建议，具体诊疗请遵医嘱。',
      sources: ['高尿酸饮食建议']
    }
  }
  if (text.includes('血糖') || text.includes('控糖')) {
    return {
      reply:
        '控糖的关键是主食质量和进食顺序，而不是完全不吃主食。\n\n' +
        '• 主食选燕麦、糙米、藜麦、荞麦，白米白面减半；\n' +
        '• 每餐先吃蔬菜，再吃蛋白质，最后吃主食；\n' +
        '• 饭后散步 15 分钟，有助于降低餐后血糖峰值。\n\n以上为饮食辅助建议，具体诊疗请遵医嘱。',
      sources: ['低 GI 饮食原则']
    }
  }
  if (text.includes('减脂') || text.includes('减肥') || text.includes('体重')) {
    return {
      reply:
        '减脂不需要挨饿，建议每天制造 300–500 kcal 的温和缺口。\n\n' +
        '• 每餐一掌心优质蛋白、一拳主食、两拳蔬菜；\n' +
        '• 少喝含糖饮料，零食换成无糖酸奶或一小把坚果；\n' +
        '• 每周 2–3 次力量训练，比单纯节食更不容易反弹。\n\n以上为饮食辅助建议，具体诊疗请遵医嘱。',
      sources: ['可持续的减脂热量缺口']
    }
  }
  return {
    reply:
      '我可以帮你解读体检指标、按口味生成一周食谱，或回答具体饮食问题。\n\n' +
      '你可以问我：“血压偏高早餐吃什么”“尿酸高能不能吃虾”“帮我搭一份减脂午餐”。',
    sources: AGENT_SOURCES
  }
}

export async function mockAdapter(config) {
  await delay(320 + Math.random() * 260)

  const method = (config.method || 'get').toLowerCase()
  const url = (config.url || '').split('?')[0]

  if (method === 'post' && url === '/auth/login') {
    const username = config.data?.username || 'testuser'
    return ok({
      token: `mock-token-${Date.now()}`,
      user_id: 1,
      username
    }, '登录成功')
  }

  if (method === 'post' && url === '/auth/register') {
    return ok(null, '注册成功，请登录')
  }

  if (method === 'post' && url === '/user/health-report') {
    return ok(null, '保存成功')
  }

  if (method === 'post' && url === '/user/health-report/upload') {
    const file = config.data instanceof FormData ? config.data.get('file') : null
    const fileName = file?.name || '体检报告'
    const isPdf = file?.type === 'application/pdf' || /\.pdf$/i.test(fileName)

    return ok(
      {
        report_id: 12,
        file_name: fileName,
        file_type: isPdf ? 'pdf' : 'image',
        extracted: {
          blood_glucose: 6.1,
          systolic_bp: 138,
          diastolic_bp: 88,
          uric_acid: 445,
          cholesterol: 5.6
        },
        recognized_fields: ['血糖', '收缩压', '舒张压', '尿酸', '总胆固醇'],
        summary: `已从${isPdf ? 'PDF' : '图片'}中识别 5 项指标，请核对后保存`
      },
      '报告识别完成'
    )
  }

  if (method === 'post' && url === '/user/preferences') {
    return ok(null, '保存成功')
  }

  if (method === 'post' && url === '/plan/generate') {
    return ok(
      { ...state.plan, plan_id: state.plan.plan_id + 1, week_start: mondayOfThisWeek() },
      '计划生成成功'
    )
  }

  if (method === 'get' && url === '/plan/latest') {
    return ok(state.plan)
  }

  if (method === 'post' && url === '/chat/analyze') {
    return analyze(config)
  }

  if (method === 'post' && url === '/chat/exercise-log') {
    return ok(null, '打卡成功，已计入今日复盘')
  }

  if (method === 'post' && url === '/users/target-preview') {
    const payload = config.data || {}
    return ok(mockTargetPlan({ ...MOCK_USER, ...payload }), '试算完成')
  }

  if (method === 'get' && /^\/users\/\d+\/weight-trend$/.test(url)) {
    return ok({
      status: 'ok',
      days_since_update: 2,
      latest_weight: MOCK_USER.weight_kg,
      trend_kg: -0.3,
      suggestion_kcal: 0,
      message: '近两周体重变化 -0.30kg，节奏接近目标，暂不调整。'
    })
  }

  if (method === 'get' && /^\/users\/\d+$/.test(url)) {
    return ok(mockUserPayload())
  }

  if (method === 'put' && /^\/users\/\d+$/.test(url)) {
    if (config.data && typeof config.data === 'object') {
      Object.assign(MOCK_USER, config.data)
    }
    return ok(mockUserPayload(), '资料已更新')
  }

  if (method === 'get' && /^\/health\/\d+$/.test(url)) {
    return ok({ ...MOCK_REPORT })
  }

  if (method === 'get' && /^\/preferences\/\d+$/.test(url)) {
    return ok({ ...MOCK_PREFERENCES })
  }

  if (method === 'get' && /^\/meal-plans\/detail\/\d+$/.test(url)) {
    const id = Number(url.split('/').pop())
    const plan = state.plans.find((item) => item.id === id)
    return plan ? ok(plan) : fail('食谱不存在', 404)
  }

  if (method === 'get' && /^\/meal-plans\/\d+$/.test(url)) {
    return ok(
      state.plans.map((plan) => ({
        id: plan.id,
        title: plan.title,
        health_summary: plan.health_summary,
        nutrition_goals: plan.nutrition_goals,
        day_count: plan.days.length,
        created_at: plan.created_at
      }))
    )
  }

  if (method === 'post' && /^\/meal-plans\/generate\/\d+$/.test(url)) {
    const planName = config.data?.plan_name || 'AI 智能周食谱'
    const id = Math.max(...state.plans.map((item) => item.id), 100) + 1
    const plan = buildPlanDetail(
      id,
      planName,
      ['高血糖', '高尿酸'],
      '已根据最新体征和口味偏好生成，每餐提供 3 个可替换选项。',
      utcDateTime()
    )
    state.plans.unshift(plan)
    return ok(plan, '食谱生成成功')
  }

  if (method === 'post' && /^\/agent\/analyze\/\d+$/.test(url)) {
    return ok(
      {
        analysis: MOCK_ANALYSIS,
        issues: ['高血糖', '餐后血糖偏高', '高胆固醇', '高尿酸'],
        report: { ...MOCK_REPORT }
      },
      '分析完成'
    )
  }

  if (method === 'post' && /^\/agent\/chat\/\d+$/.test(url)) {
    const result = mockAgentReply(config.data?.message)
    return ok(
      {
        reply: result.reply,
        answer: result.reply,
        sources: result.sources,
        issues: ['高血糖', '高尿酸']
      },
      '回答完成'
    )
  }

  return fail('接口不存在', 404)
}
