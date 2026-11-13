<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getLatestPlan } from '../api/plan'
import { getTodayIot } from '../api/iot'
import { getTodayExerciseLogs, getTodayMealLogs } from '../utils/dailyLog'
import StatTile from '../components/StatTile.vue'

const router = useRouter()

const loading = ref(true)
const plan = ref(null)
const iot = ref({ weight: 0, steps: 0, last_sync_time: '' })
const exerciseLogs = ref([])
const mealLogs = ref([])

const weekdayIndex = (new Date().getDay() + 6) % 7
const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

const dateText = computed(() => {
  const d = new Date()
  return `${d.getMonth() + 1}月${d.getDate()}日 ${weekdays[d.getDay()]}`
})

const target = computed(() => plan.value?.target_calories || 1400)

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

const steps = computed(() => Number(iot.value.steps || 0))

// 步行消耗按约 0.04 kcal/步 估算，仅用于方向性复盘，不追求精确
const stepBurn = computed(() => Math.round(steps.value * 0.04))

const workoutBurn = computed(() =>
  exerciseLogs.value.reduce((sum, log) => sum + Number(log.calories_burn || 0), 0)
)

const totalBurn = computed(() => stepBurn.value + workoutBurn.value)
const available = computed(() => target.value + totalBurn.value)
const balance = computed(() => available.value - consumed.value)
const isDeficit = computed(() => balance.value >= 0)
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

  if (steps.value < 8000) {
    items.push(`步数 ${steps.value.toLocaleString()}，还没到 8,000，晚饭后散步 15 分钟就够。`)
  } else {
    items.push('今日步数已经达标，继续保持这个节奏。')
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
  }

  return items
})

async function load() {
  loading.value = true
  try {
    const [planData, iotData] = await Promise.all([getLatestPlan(), getTodayIot()])
    plan.value = planData
    iot.value = iotData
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
      </div>

      <div class="balance-badge" :class="{ surplus: !isDeficit }">
        <span>{{ isDeficit ? '今日结余' : '今日盈余' }}</span>
        <strong>{{ Math.abs(balance).toLocaleString() }}</strong>
        <small>kcal</small>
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
        :note="`步数 ${stepBurn.toLocaleString()} + 打卡 ${workoutBurn.toLocaleString()}`"
      />
      <StatTile
        label="可用额度"
        icon="Odometer"
        :value="available.toLocaleString()"
        unit="kcal"
        note="目标热量 + 运动回补"
      />
      <StatTile
        label="今日步数"
        icon="TrendCharts"
        :value="steps.toLocaleString()"
        unit="步"
        :note="iot.last_sync_time ? `同步于 ${iot.last_sync_time.slice(11, 16)}` : '待同步'"
      />
    </section>

    <section class="review-grid">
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
            <span>步数消耗（{{ steps.toLocaleString() }} 步）</span>
            <b class="plus">+{{ stepBurn.toLocaleString() }} kcal</b>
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

      <div class="card">
        <div class="card-head">
          <h3 class="card-title">今日运动打卡</h3>
          <span class="card-sub">
            {{ exerciseLogs.length ? `${exerciseLogs.length} 次` : '暂无' }}
          </span>
        </div>

        <div v-if="exerciseLogs.length" class="log-list">
          <div v-for="log in exerciseLogs" :key="log.id" class="log-row">
            <span class="log-icon"><el-icon><Stopwatch /></el-icon></span>
            <div class="log-info">
              <strong>{{ log.name }}</strong>
              <small>{{ log.duration }}</small>
            </div>
            <b class="log-burn">−{{ log.calories_burn }} kcal</b>
          </div>
        </div>

        <el-empty v-else :image-size="64" description="今天还没有运动打卡">
          <el-button type="primary" plain size="small" @click="router.push('/consult')">
            去 AI 营养师打卡
          </el-button>
        </el-empty>
      </div>
    </section>

    <section class="card advice-card">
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
    </section>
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
  grid-template-columns: 1.15fr 1fr;
  gap: 16px;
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

  .balance-badge {
    width: 100%;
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
</style>
