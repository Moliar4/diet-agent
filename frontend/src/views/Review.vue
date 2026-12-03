<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getLatestPlan } from '../api/plan'
import { getUserProfile } from '../api/user'
import { logExercise } from '../api/chat'
import { useUserStore } from '../stores/user'
import {
  addExerciseLog,
  dateKey,
  getAllDietChecks,
  getAllExerciseLogs,
  getTodayExerciseLogs,
  getTodayMealLogs,
  setDietCheck
} from '../utils/dailyLog'
import { exerciseEmoji } from '../utils/emoji'
import { RICE_BOWL_GRAMS, RICE_BOWL_KCAL } from '../utils/portionUnits'
import StatTile from '../components/StatTile.vue'
import riceBowlIcon from '../assets/rice-bowl.png'

const router = useRouter()
const user = useUserStore()

const WEIGHT_KEY = 'diet_weight_goal'

function loadWeight() {
  try {
    const saved = JSON.parse(localStorage.getItem(WEIGHT_KEY))
    if (saved && Number.isFinite(saved.current) && Number.isFinite(saved.target)) {
      return saved
    }
  } catch {
    /* 忽略损坏的本地数据 */
  }
  return { current: 62, target: 58 }
}

const loading = ref(true)
const plan = ref(null)
const profile = ref(null)
const weight = ref(loadWeight())
const exerciseLogs = ref([])
const allExerciseLogs = ref([])
const selectedDayKey = ref(dateKey())
const dietChecks = ref({})
const mealLogs = ref([])

const weekdayIndex = (new Date().getDay() + 6) % 7
const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

const dateText = computed(() => {
  const d = new Date()
  return `${d.getMonth() + 1}月${d.getDate()}日 ${weekdays[d.getDay()]}`
})

const targetPlan = computed(() => profile.value?.target_plan || null)
const target = computed(() => targetPlan.value?.daily_calories || plan.value?.target_calories || 1400)

const today = computed(() => {
  if (!plan.value?.days?.length) return null
  return plan.value.days[weekdayIndex] || plan.value.days[0]
})

const planConsumed = computed(() => {
  if (!today.value) return 0
  return today.value.meals.reduce((sum, meal) => sum + meal.calories, 0)
})

const extraCalories = computed(() =>
  mealLogs.value.reduce((sum, meal) => sum + Number(meal.calories || 0), 0)
)

const consumed = computed(() => planConsumed.value + extraCalories.value)

const workoutBurn = computed(() =>
  exerciseLogs.value.reduce((sum, log) => sum + Number(log.calories_burn || 0), 0)
)

const totalBurn = computed(() => workoutBurn.value)
const available = computed(() => target.value + totalBurn.value)
const balance = computed(() => available.value - consumed.value)
const isDeficit = computed(() => balance.value >= 0)

// 月历：和选目标日期一样的 7 列日历，按本地日期归组打卡
const now = new Date()
const viewMonth = ref(new Date(now.getFullYear(), now.getMonth(), 1))
const monthLabel = computed(
  () => `${viewMonth.value.getFullYear()}年${viewMonth.value.getMonth() + 1}月`
)
const calendarDays = computed(() => {
  const first = viewMonth.value
  const offset = (first.getDay() + 6) % 7
  const start = new Date(first)
  start.setDate(first.getDate() - offset)
  const daysInMonth = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate()
  const cellCount = Math.ceil((offset + daysInMonth) / 7) * 7
  return Array.from({ length: cellCount }, (_, index) => {
    const d = new Date(start)
    d.setDate(start.getDate() + index)
    const key = dateKey(d)
    const logs = allExerciseLogs.value.filter((item) => item.date === key)
    const rawDiet = dietChecks.value[key]
    const diet = rawDiet && typeof rawDiet === 'object'
      ? Boolean(rawDiet.done)
      : (rawDiet === true || rawDiet === false ? rawDiet : null)
    return {
      key,
      day: d.getDate(),
      month: d.getMonth() + 1,
      inMonth: d.getMonth() === first.getMonth(),
      isToday: key === dateKey(),
      count: logs.length,
      burn: logs.reduce((sum, item) => sum + Number(item.calories_burn || 0), 0),
      diet
    }
  })
})
const monthLogs = computed(() =>
  allExerciseLogs.value.filter((item) => String(item.date || '').startsWith(
    `${viewMonth.value.getFullYear()}-${String(viewMonth.value.getMonth() + 1).padStart(2, '0')}`
  ))
)
const monthExerciseCount = computed(() => monthLogs.value.length)
const monthExerciseBurn = computed(() =>
  monthLogs.value.reduce((sum, item) => sum + Number(item.calories_burn || 0), 0)
)
const monthDietCount = computed(
  () => calendarDays.value.filter((d) => d.inMonth && d.diet !== null).length
)
const selectedDay = computed(() => calendarDays.value.find((d) => d.key === selectedDayKey.value) || null)
const selectedDayLogs = computed(() =>
  allExerciseLogs.value.filter((item) => item.date === selectedDayKey.value)
)
const selectedDiet = computed(() => {
  const raw = dietChecks.value[selectedDayKey.value]
  if (raw && typeof raw === 'object') return Boolean(raw.done)
  if (raw === true || raw === false) return raw
  return null
})

const showLogDialog = ref(false)
const logSaving = ref(false)
const exerciseOptions = [
  { id: 1, name: '慢跑', rate: 6.67, duration: 30 },
  { id: 3, name: '快走', rate: 3.75, duration: 40 },
  { id: 4, name: '游泳', rate: 7.33, duration: 30 },
  { id: 5, name: '上肢训练', rate: 6.0, duration: 20 },
  { id: 6, name: '拉伸运动', rate: 3.0, duration: 15 }
]
const logForm = reactive({ exercise_id: 1, duration: 30 })
const selectedExercise = computed(
  () => exerciseOptions.find((item) => item.id === logForm.exercise_id) || exerciseOptions[0]
)
const logBurn = computed(() =>
  Math.max(1, Math.round(selectedExercise.value.rate * Number(logForm.duration || 0)))
)

function openLogDialog() {
  logForm.exercise_id = 1
  logForm.duration = 30
  showLogDialog.value = true
}

async function saveExerciseLog() {
  if (logSaving.value) return
  logSaving.value = true
  const duration = `${logForm.duration} 分钟`
  try {
    addExerciseLog({
      exercise_id: selectedExercise.value.id,
      name: selectedExercise.value.name,
      duration,
      calories_burn: logBurn.value
    })
    allExerciseLogs.value = getAllExerciseLogs()
    exerciseLogs.value = getTodayExerciseLogs()
    selectedDayKey.value = dateKey()
    try {
      await logExercise({
        exercise_id: selectedExercise.value.id,
        name: selectedExercise.value.name,
        duration,
        calories_burn: logBurn.value
      })
    } catch {
      /* 后端失败不影响本地打卡 */
    }
    showLogDialog.value = false
    ElMessage.success(`已记录 ${selectedExercise.value.name} ${duration}，约 ${logBurn.value} kcal`)
  } finally {
    logSaving.value = false
  }
}

function shiftMonth(delta) {
  viewMonth.value = new Date(
    viewMonth.value.getFullYear(),
    viewMonth.value.getMonth() + delta,
    1
  )
}

function markDiet(value) {
  dietChecks.value = setDietCheck(value, selectedDayKey.value)
  ElMessage.success(value ? '已标记为完成' : '已标记为未完成')
}

// 把结余/盈余折算成「几份米饭」，给数字一个可感知的参照。
// 一份按 174 kcal 计，数量取整数；不足半份时显示「<1」。
const riceServings = computed(() =>
  Math.round(Math.abs(balance.value) / RICE_BOWL_KCAL)
)

const riceServingsText = computed(() => {
  if (riceServings.value > 0) return String(riceServings.value)
  return Math.abs(balance.value) > 0 ? '<1' : '0'
})

const riceIconTitle = computed(() =>
  `按每份米饭 ${RICE_BOWL_KCAL} kcal 折算，今日${isDeficit.value ? '剩余' : '超出'}约 ${riceServingsText.value} 份（${Math.abs(balance.value)} kcal）`
)

const riceHintLabel = computed(() =>
  isDeficit.value ? '这笔余量' : '这顿超出的量'
)

const usedRatio = computed(() =>
  Math.min(100, Math.round((consumed.value / Math.max(available.value, 1)) * 100))
)

const advice = computed(() => {
  const items = []

  if (balance.value < 0) {
    items.push(
      `今天热量盈余约 ${Math.abs(balance.value)} kcal，不用内疚，明天午餐少半份主食就能拉回来。`
    )
    items.push('也可以现在去快走 30 分钟（约 150 kcal），把额度换回来。')
  } else {
    items.push(
      `今天还有 ${balance.value} kcal 余量，不用刻意补，按计划吃好明天三餐即可。`
    )
  }

  if (mealLogs.value.length) {
    items.push(
      `今天额外记录了 ${mealLogs.value.length} 顿（${extraCalories.value} kcal），已计入复盘，不用再心算。`
    )
  }

  if (exerciseLogs.value.length) {
    items.push(
      `已完成 ${exerciseLogs.value.length} 次运动打卡，合计回补 ${workoutBurn.value} kcal。`
    )
  } else {
    items.push('今天还没有运动打卡，饭后散步 15 分钟也算一次活动。')
  }

  return items
})

async function load() {
  loading.value = true
  try {
    const [planData, profileData] = await Promise.all([
      getLatestPlan(),
      user.userId ? getUserProfile(user.userId) : Promise.resolve(null)
    ])
    plan.value = planData
    profile.value = profileData
    if (profileData) {
      weight.value = {
        current: profileData.weight_kg ?? weight.value.current,
        target: profileData.target_weight_kg ?? weight.value.target
      }
    }
    allExerciseLogs.value = getAllExerciseLogs()
    dietChecks.value = getAllDietChecks()
    exerciseLogs.value = getTodayExerciseLogs()
    mealLogs.value = getTodayMealLogs()
  } catch (error) {
    ElMessage.error(error.message || '复盘数据加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-stack">
    <section class="card review-hero" :class="{ surplus: !isDeficit }">
      <div class="hero-copy">
        <span class="hero-eyebrow">每日复盘 · {{ dateText }}</span>
        <h2>{{ isDeficit ? '今天在预算内，继续保持。' : '今天有点超，但不用焦虑。' }}</h2>
        <p v-if="isDeficit">
          饮食摄入 {{ consumed.toLocaleString() }} kcal，运动回补
          {{ totalBurn.toLocaleString() }} kcal，今日还有
          <b>{{ balance.toLocaleString() }} kcal</b> 余量。
        </p>
        <p v-else>
          饮食摄入 {{ consumed.toLocaleString() }} kcal，比可用额度多
          <b>{{ Math.abs(balance).toLocaleString() }} kcal</b>。选一项运动，或微调明天即可。
        </p>

        <p
          v-if="riceServings > 0"
          class="rice-hint"
          :title="`按一拳头米饭约 ${RICE_BOWL_GRAMS}g ≈ ${RICE_BOWL_KCAL} kcal 折算`"
        >
          <span class="rice-hint-label">{{ riceHintLabel }}</span>
          约等于 <b>{{ riceServings }}</b> 碗米饭
          <span class="rice-hint-sub">（一碗 {{ RICE_BOWL_GRAMS }}g / {{ RICE_BOWL_KCAL }} kcal）</span>
        </p>
      </div>

      <div class="balance-cluster">
        <div class="rice-icon" :class="{ surplus: !isDeficit }" :title="riceIconTitle">
          <div class="rice-row">
            <img v-for="n in riceServings" :key="n" :src="riceBowlIcon" alt="" />
          </div>
          <span class="rice-icon-caption">
            {{ isDeficit ? '约剩' : '约超' }} <b>{{ riceServingsText }}</b> 份
          </span>
        </div>

        <div class="balance-badge" :class="{ surplus: !isDeficit }">
          <span>{{ isDeficit ? '今日结余' : '今日盈余' }}</span>
          <strong>{{ Math.abs(balance).toLocaleString() }}</strong>
          <small>kcal</small>
        </div>
      </div>
    </section>

    <section class="stat-grid">
      <StatTile
        label="饮食摄入"
        icon="ForkSpoon"
        :value="consumed.toLocaleString()"
        unit="kcal"
        :note="`${today?.meals.length || 0} 餐 + ${mealLogs.length} 次记录 · 目标 ${target.toLocaleString()} kcal`"
      />
      <StatTile
        label="活动消耗"
        icon="Position"
        :value="totalBurn.toLocaleString()"
        unit="kcal"
        :note="`运动打卡 ${exerciseLogs.length} 次`"
      />
      <StatTile
        label="可用额度"
        icon="Odometer"
        :value="available.toLocaleString()"
        unit="kcal"
        note="目标热量 + 运动回补"
      />
      <StatTile
        label="当前体重"
        icon="TrendCharts"
        :value="weight.current"
        unit="kg"
        :note="`目标 ${weight.target} kg`"
      />
    </section>

    <section class="review-grid">
      <div class="review-left">
      <div class="card">
        <div class="card-head">
          <h3 class="card-title">收支明细</h3>
          <span class="card-sub">按可用额度折算</span>
        </div>

        <div class="ledger">
          <div class="ledger-row">
            <span>饮食计划摄入</span>
            <b>{{ planConsumed.toLocaleString() }} kcal</b>
          </div>
          <div v-if="mealLogs.length" class="ledger-row">
            <span>拍照额外记录（{{ mealLogs.length }} 次）</span>
            <b>{{ extraCalories.toLocaleString() }} kcal</b>
          </div>
          <div class="ledger-row">
            <span>基础热量预算</span>
            <b class="plus">+{{ target.toLocaleString() }} kcal</b>
          </div>
          <div class="ledger-row">
            <span>运动打卡（{{ exerciseLogs.length }} 次）</span>
            <b class="plus">+{{ workoutBurn.toLocaleString() }} kcal</b>
          </div>

          <div class="ledger-bar">
            <span :style="{ width: `${usedRatio}%` }"></span>
          </div>
          <div class="ledger-scale">
            <span>已摄入 {{ usedRatio }}%</span>
            <span>可用 {{ available.toLocaleString() }} kcal</span>
          </div>

          <div class="ledger-row total">
            <span>今日结余</span>
            <b :class="{ warn: !isDeficit }">
              {{ balance >= 0 ? '+' : '' }}{{ balance.toLocaleString() }} kcal
            </b>
          </div>
        </div>
      </div>

      <div class="card advice-card">
        <div class="card-head">
          <h3 class="card-title">给明天的建议</h3>
          <span class="card-sub">非审判式，只看方向</span>
        </div>

        <ul class="advice-list">
          <li v-for="(item, index) in advice" :key="index">
            <el-icon><Check /></el-icon>
            <span>{{ item }}</span>
          </li>
        </ul>

        <div class="advice-actions">
          <el-button type="primary" plain @click="router.push('/consult')">记录这一顿</el-button>
          <el-button text @click="router.push('/meal-plans')">查看一周食谱</el-button>
        </div>
      </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3 class="card-title">运动打卡日历</h3>
          <span class="card-sub">
            运动 {{ monthExerciseCount }} 次 · {{ monthExerciseBurn.toLocaleString() }} kcal
            · 饮食 {{ monthDietCount }} 天
          </span>
          <el-button size="small" type="primary" plain @click="openLogDialog">
            记录运动
          </el-button>
        </div>

        <div class="diet-check" :class="{ done: selectedDiet === true, over: selectedDiet === false }">
          <div class="diet-check-copy">
            <strong>
              {{ selectedDayKey === dateKey() ? '今日目标' : '目标打卡' }}
              · {{ selectedDay ? `${selectedDay.month}月${selectedDay.day}日` : '' }}
            </strong>
            <span v-if="selectedDiet === null">
              {{ selectedDayKey === dateKey() ? '今天完成目标了吗？' : '这一天完成目标了吗？' }}
            </span>
            <span v-else-if="selectedDiet">已完成 · 已标记为完成</span>
            <span v-else>未完成 · 已标记为未完成</span>
          </div>
          <div class="diet-check-actions">
            <el-button size="small" :type="selectedDiet === true ? 'success' : 'default'" @click="markDiet(true)">
              ✓ 完成
            </el-button>
            <el-button size="small" :type="selectedDiet === false ? 'danger' : 'default'" @click="markDiet(false)">
              ✗ 未完成
            </el-button>
          </div>
        </div>

        <div class="month-head">
          <button type="button" class="month-nav" @click="shiftMonth(-1)">‹</button>
          <strong>{{ monthLabel }}</strong>
          <button type="button" class="month-nav" @click="shiftMonth(1)">›</button>
        </div>

        <div class="month-weekdays">
          <span v-for="w in ['一', '二', '三', '四', '五', '六', '日']" :key="w">{{ w }}</span>
        </div>

        <div class="month-grid">
          <button
            v-for="d in calendarDays"
            :key="d.key"
            type="button"
            class="month-day"
            :class="{
              muted: !d.inMonth,
              today: d.isToday,
              active: d.key === selectedDayKey,
              done: d.count > 0
            }"
            @click="selectedDayKey = d.key"
          >
            <span>{{ d.day }}</span>
            <i v-if="d.count" class="month-dot">{{ d.count }}</i>
            <i v-if="d.diet === true" class="diet-mark ok">✓</i>
            <i v-else-if="d.diet === false" class="diet-mark no">✗</i>
          </button>
        </div>

        <div class="selected-day-head">
          {{ selectedDay ? `${selectedDay.month}月${selectedDay.day}日` : '当天' }}
          · {{ selectedDayLogs.length }} 次打卡
        </div>

        <div v-if="selectedDayLogs.length" class="log-list">
          <div v-for="log in selectedDayLogs" :key="log.id" class="log-row">
            <span class="log-icon">{{ exerciseEmoji(log.name) || '⏱️' }}</span>
            <div class="log-info">
              <strong>{{ log.name }}</strong>
              <small>{{ log.duration }}</small>
            </div>
            <b class="log-burn">−{{ log.calories_burn }} kcal</b>
          </div>
        </div>

        <div v-else class="calendar-empty">
          <span>{{ selectedDayKey === dateKey() ? '今天还没有运动打卡，饭后散步 15 分钟也算一次。' : '这一天没有运动打卡。' }}</span>
        </div>
      </div>
    </section>

    <el-dialog v-model="showLogDialog" title="记录一次运动" width="420px">
      <el-form label-width="76px">
        <el-form-item label="运动">
          <el-select v-model="logForm.exercise_id" style="width: 100%">
            <el-option
              v-for="item in exerciseOptions"
              :key="item.id"
              :label="`${item.name}（${item.rate} kcal/分钟）`"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="时长">
          <el-input-number v-model="logForm.duration" :min="1" :max="300" :step="5" />
          <span class="dialog-unit">分钟</span>
        </el-form-item>
        <el-form-item label="预计消耗">
          <strong class="dialog-burn">{{ logBurn }} kcal</strong>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showLogDialog = false">取消</el-button>
        <el-button type="primary" :loading="logSaving" @click="saveExerciseLog">保存打卡</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.review-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  padding: 24px 28px;
  background:
    radial-gradient(620px 220px at 88% 0%, rgba(15, 157, 110, .12), transparent 70%),
    var(--surface);
}

.review-hero.surplus {
  background:
    radial-gradient(620px 220px at 88% 0%, rgba(196, 106, 9, .1), transparent 70%),
    var(--surface);
}

.hero-copy {
  min-width: 0;
}

.hero-eyebrow {
  font-size: 11px;
  letter-spacing: .14em;
  color: var(--muted);
}

/* 结余/盈余折算成「几碗米饭」，给数字一个可感知的参照 */
.rice-hint {
  display: inline-flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 10px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(15, 157, 110, .09);
  font-size: 12px;
  color: var(--primary-ink);
}

.rice-hint b {
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}

.rice-hint-label {
  margin-right: 2px;
  color: var(--muted);
}

.rice-hint-sub {
  color: var(--muted);
  font-size: 11px;
}

.review-hero.surplus .rice-hint {
  background: rgba(196, 106, 9, .1);
  color: var(--warn);
}

.hero-copy h2 {
  margin-top: 8px;
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -.01em;
}

.hero-copy p {
  margin-top: 8px;
  max-width: 640px;
  font-size: 12.5px;
  line-height: 1.8;
  color: #52665b;
}

.hero-copy b {
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.review-hero.surplus .hero-copy b {
  color: var(--warn);
}

.balance-cluster {
  flex: none;
  display: flex;
  align-items: center;
  gap: 16px;
}

.rice-icon {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.rice-row {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  flex-wrap: wrap;
  gap: 2px;
  max-width: 360px;
  min-height: 32px;
}

.rice-row img {
  display: block;
  width: 30px;
  height: auto;
  user-select: none;
  pointer-events: none;
}

.rice-icon-caption {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
}

.rice-icon-caption b {
  font-size: 15px;
  font-weight: 700;
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.rice-icon.surplus .rice-icon-caption b {
  color: var(--warn);
}

.balance-badge {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 128px;
  height: 128px;
  border-radius: 50%;
  border: 1.5px solid var(--primary);
  background: var(--primary-soft);
  color: var(--primary-ink);
}

.balance-badge.surplus {
  border-color: #e4c9a6;
  background: #fdf5ea;
  color: var(--warn);
}

.balance-badge span {
  font-size: 10.5px;
  letter-spacing: .08em;
  opacity: .8;
}

.balance-badge strong {
  margin-top: 2px;
  font-size: 28px;
  font-weight: 750;
  line-height: 1.1;
  letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}

.balance-badge small {
  font-size: 10.5px;
  opacity: .7;
}

.review-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  align-items: stretch;
}

.review-left {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
  height: 100%;
}

@media (min-width: 981px) {
  .review-left .card {
    flex: 1 1 0;
  }
}

.ledger {
  padding: 8px 22px 20px;
}

.ledger-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 9px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 12.5px;
  color: var(--muted);
}

.ledger-row b {
  color: var(--ink);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.ledger-row b.plus {
  color: var(--primary-ink);
}

.ledger-row.total {
  margin-top: 4px;
  padding-top: 12px;
  border-bottom: 0;
  font-size: 13.5px;
  color: var(--ink);
}

.ledger-row.total b {
  font-size: 17px;
  font-weight: 700;
  color: var(--primary-ink);
}

.ledger-row.total b.warn {
  color: var(--warn);
}

.ledger-bar {
  height: 8px;
  margin-top: 14px;
  border-radius: 99px;
  background: #e7f1ec;
  overflow: hidden;
}

.ledger-bar span {
  display: block;
  height: 100%;
  border-radius: 99px;
  background: var(--primary);
  transition: width .3s ease;
}

.ledger-scale {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 6px;
  font-size: 11px;
  color: #93a59a;
}

.log-list {
  padding: 8px 22px 18px;
}

.week-calendar {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  padding: 14px 22px 8px;
}

.day-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 9px 2px 8px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fbfdfc;
}

.day-cell.today {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.day-cell.done .day-mark {
  color: var(--primary);
}

.day-label {
  font-size: 10.5px;
  color: var(--muted);
}

.day-num {
  font-size: 14px;
  font-weight: 650;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.day-mark {
  font-size: 12px;
  line-height: 1;
  color: #c3cec7;
}

.day-meta {
  font-size: 10px;
  color: var(--muted);
  white-space: nowrap;
}

.calendar-empty {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 8px 22px 18px;
  font-size: 12px;
  color: var(--muted);
}

.day-selector {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  padding: 14px 22px 4px;
}

.day-tab {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 8px 2px 7px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fbfdfc;
  color: var(--muted);
  cursor: pointer;
  transition: border-color .15s, background .15s;
}

.day-tab:hover {
  border-color: var(--primary);
}

.day-tab.active {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.day-tab.done .day-num {
  color: var(--primary-ink);
}

.day-tab .day-label {
  font-size: 10.5px;
}

.day-tab .day-num {
  font-size: 14px;
  font-weight: 650;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.day-count {
  position: absolute;
  top: 4px;
  right: 5px;
  min-width: 13px;
  height: 13px;
  padding: 0 3px;
  border-radius: 7px;
  background: var(--primary);
  color: #fff;
  font-size: 9px;
  line-height: 13px;
  text-align: center;
}

.selected-day-head {
  padding: 6px 22px 0;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--primary-ink);
}

.diet-check {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin: 12px 22px 0;
  padding: 10px 12px;
  border: 1px dashed var(--line);
  border-radius: 10px;
  background: #fbfdfc;
}

.diet-check.done {
  border-color: rgba(15, 157, 110, .35);
  background: #f3faf7;
}

.diet-check.over {
  border-color: #e8c1b8;
  background: #fdf6f4;
}

.diet-status {
  flex: none;
  font-size: 12px;
  font-weight: 700;
  color: var(--primary-ink);
}

.diet-check.over .diet-status {
  color: #a24d3b;
}

.diet-check-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.diet-check-copy strong {
  font-size: 12.5px;
  color: var(--ink);
}

.diet-check-copy span {
  font-size: 11px;
  color: var(--muted);
}

.diet-check-actions {
  display: flex;
  gap: 6px;
}

.month-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 18px 0;
  font-size: 13px;
  color: var(--ink);
}

.month-nav {
  width: 26px;
  height: 26px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  color: var(--muted);
  font-size: 16px;
  line-height: 1;
  cursor: pointer;
}

.month-nav:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.month-weekdays,
.month-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
}

.month-weekdays {
  padding: 4px 18px 0;
  font-size: 10px;
  color: var(--muted);
  text-align: center;
}

.month-grid {
  gap: 2px;
  padding: 2px 18px 4px;
}

.month-day {
  position: relative;
  height: 32px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--ink);
  font-size: 11px;
  cursor: pointer;
}

.month-day.muted {
  color: #c6d0c9;
}

.month-day.today {
  border-color: var(--primary);
}

.month-day.active {
  background: var(--primary);
  color: #fff;
}

.month-day.done .month-dot {
  display: block;
}

.month-dot {
  position: absolute;
  right: 3px;
  bottom: 3px;
  min-width: 11px;
  height: 11px;
  padding: 0 2px;
  border-radius: 6px;
  background: var(--primary);
  color: #fff;
  font-size: 8px;
  line-height: 11px;
  font-style: normal;
  text-align: center;
}

.month-day.active .month-dot {
  background: #fff;
  color: var(--primary);
}

.diet-mark {
  position: absolute;
  left: 3px;
  bottom: 2px;
  font-size: 9px;
  font-style: normal;
  font-weight: 700;
}

.diet-mark.ok {
  color: #0f9d6e;
}

.diet-mark.no {
  color: #c0503a;
}

.month-day.active .diet-mark {
  color: #fff;
}

.dialog-unit {
  margin-left: 8px;
  font-size: 12px;
  color: var(--muted);
}

.dialog-burn {
  font-size: 16px;
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.log-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px dashed var(--line);
}

.log-row:last-child {
  border-bottom: 0;
}

.log-icon {
  width: 34px;
  height: 34px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary-ink);
}

.log-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.log-info strong {
  font-size: 13px;
  font-weight: 600;
}

.log-info small {
  margin-top: 1px;
  font-size: 11.5px;
  color: var(--muted);
}

.log-burn {
  margin-left: auto;
  font-size: 13px;
  font-weight: 650;
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.advice-card {
  padding-bottom: 18px;
}

.advice-inline {
  margin: 14px 22px 18px;
  padding-top: 12px;
  border-top: 1px dashed var(--line);
}

.advice-inline-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
}

.advice-inline-head strong {
  font-size: 13px;
  color: var(--ink);
}

.advice-inline-head span {
  font-size: 11px;
  color: var(--muted);
}

.advice-inline .advice-list {
  padding: 0;
}

.advice-inline .advice-actions {
  padding: 0;
}

.advice-list {
  margin: 6px 0 0;
  padding: 0 22px;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.advice-list li {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  font-size: 12.5px;
  line-height: 1.75;
  color: #43564c;
}

.advice-list .el-icon {
  margin-top: 3px;
  flex: none;
  color: var(--primary);
}

.advice-actions {
  display: flex;
  gap: 10px;
  margin-top: 16px;
  padding: 0 22px;
}

@media (max-width: 980px) {
  .review-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .review-hero {
    flex-direction: column;
    align-items: flex-start;
    padding: 20px 18px;
  }

  .balance-cluster {
    width: 100%;
    gap: 10px;
  }

  .rice-icon {
    flex: 0 1 auto;
    min-width: 0;
  }

  .rice-row {
    gap: 1px;
    max-width: 100%;
    min-height: 24px;
  }

  .rice-row img {
    width: 20px;
  }

  .rice-icon-caption {
    font-size: 10.5px;
  }

  .balance-cluster .balance-badge {
    flex: 1;
    width: auto;
    height: auto;
    flex-direction: row;
    gap: 8px;
    padding: 12px 16px;
    border-radius: 14px;
  }

  .balance-badge strong {
    font-size: 24px;
  }

  .ledger {
    padding: 8px 16px 18px;
  }

  .log-list {
    padding: 8px 16px 16px;
  }

  .advice-list,
  .advice-actions {
    padding: 0 16px;
  }
}

@media (max-width: 480px) {
  .rice-row img {
    width: 16px;
  }
}
</style>
