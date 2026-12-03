<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getLatestPlan, generatePlan } from '../api/plan'
import { getUserProfile, updateUserProfile, getWeatherAdvice, getWeightTrend } from '../api/user'
import { useUserStore } from '../stores/user'
import { getTodayMealLogs } from '../utils/dailyLog'
import { foodEmoji, mealEmoji } from '../utils/emoji'
import StatTile from '../components/StatTile.vue'
import CalorieRing from '../components/CalorieRing.vue'
import MacroChart from '../components/MacroChart.vue'
import WeightPanel from '../components/WeightPanel.vue'
import { RICE_BOWL_KCAL } from '../utils/portionUnits'
import riceBowlIcon from '../assets/rice-bowl.png'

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

const user = useUserStore()
const router = useRouter()

const loading = ref(true)
const savingWeight = ref(false)
const generatingPlan = ref(false)
const plan = ref(null)
const profile = ref(null)
const weight = ref(loadWeight())
const mealLogs = ref([])
const weather = ref(null)
const city = ref('')
const trend = ref(null)

const weekdayIndex = (new Date().getDay() + 6) % 7

const today = computed(() => {
  if (!plan.value?.days?.length) return null
  return plan.value.days[weekdayIndex] || plan.value.days[0]
})

const targetPlan = computed(() => profile.value?.target_plan || null)
const target = computed(() => targetPlan.value?.daily_calories || plan.value?.target_calories || 1400)
const planTarget = computed(() => plan.value?.target_calories || 0)
const planOutdated = computed(() =>
  Boolean(plan.value && targetPlan.value && Math.abs(target.value - planTarget.value) >= 50)
)
const activity = computed(() => profile.value?.activity_level || 'light')

const planConsumed = computed(() => {
  if (!today.value) return 0
  return today.value.meals.reduce((sum, m) => sum + m.calories, 0)
})

const extraCalories = computed(() =>
  mealLogs.value.reduce((sum, meal) => sum + Number(meal.calories || 0), 0)
)

const consumed = computed(() => planConsumed.value + extraCalories.value)

const remaining = computed(() => target.value - consumed.value)

// 把今日摄入折算成「几碗米饭」，与每日复盘使用同一口径（174 kcal/碗）。
const intakeRiceServings = computed(() =>
  Math.round(consumed.value / RICE_BOWL_KCAL)
)

const intakeRiceText = computed(() => {
  if (intakeRiceServings.value > 0) return String(intakeRiceServings.value)
  return consumed.value > 0 ? '<1' : '0'
})

const intakeRiceTitle = computed(() =>
  `按每份米饭 ${RICE_BOWL_KCAL} kcal 折算，今日摄入约 ${intakeRiceText.value} 份（${consumed.value.toLocaleString()} kcal）`
)

const macros = computed(() => {
  const totals = { protein: 0, carbs: 0, fat: 0 }
  today.value?.meals.forEach((m) => {
    totals.protein += m.protein
    totals.carbs += m.carbs
    totals.fat += m.fat
  })
  mealLogs.value.forEach((m) => {
    totals.protein += Number(m.protein || 0)
    totals.carbs += Number(m.carbs || 0)
    totals.fat += Number(m.fat || 0)
  })
  return [
    { label: '蛋白质', value: totals.protein, target: 100 },
    { label: '碳水', value: totals.carbs, target: 170 },
    { label: '脂肪', value: totals.fat, target: 50 }
  ]
})

const weightGap = computed(() => Number(weight.value.current) - Number(weight.value.target))

const weightGapNote = computed(() => {
  if (!Number.isFinite(weightGap.value) || weightGap.value === 0) return '已达到目标体重'
  return weightGap.value > 0
    ? `还需减 ${weightGap.value.toFixed(1)} kg`
    : `还需增 ${Math.abs(weightGap.value).toFixed(1)} kg`
})

const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
const dateText = computed(() => {
  const d = new Date()
  return `${d.getMonth() + 1}月${d.getDate()}日 ${weekdays[d.getDay()]}`
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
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
      city.value = profileData.city ?? ''
      await loadWeather()
      await loadTrend()
    }
    mealLogs.value = getTodayMealLogs()
  } catch (error) {
    ElMessage.error(error.message || '数据加载失败')
  } finally {
    loading.value = false
  }
}

async function loadTrend() {
  if (!user.userId) return
  try {
    trend.value = await getWeightTrend(user.userId)
  } catch {
    trend.value = null
  }
}

function scrollToWeight() {
  document.getElementById('weight-panel')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

// 天气 API（外部数据源）：按用户所在城市拉取运动建议，
// 接口降级（未配 Key / 网络异常）时静默隐藏横幅，不影响主流程
async function loadWeather() {
  weather.value = null
  if (!city.value) return
  try {
    const w = await getWeatherAdvice(city.value)
    if (w?.available) weather.value = w
  } catch {
    /* 天气失败不影响页面 */
  }
}

async function handleSaveWeight(values) {
  if (savingWeight.value) return
  if (!user.userId) {
    ElMessage.warning('请先登录后再保存体重')
    return
  }
  savingWeight.value = true
  try {
    const oldTarget = target.value
    const updated = await updateUserProfile(user.userId, {
      weight_kg: values.current,
      target_weight_kg: values.target,
      goal_type: values.goal_type,
      training_intensity: values.training_intensity,
      activity_level: values.activity_level,
      target_date: values.target_date || null,
      city: values.city || null
    })
    profile.value = updated
    weight.value = {
      current: updated.weight_kg ?? values.current,
      target: updated.target_weight_kg ?? values.target
    }
    const cityChanged = (updated.city ?? '') !== city.value
    city.value = updated.city ?? ''
    localStorage.setItem(WEIGHT_KEY, JSON.stringify(weight.value))
    if (cityChanged) {
      // 城市变了立即刷新天气横幅；没配好时静默隐藏
      await loadWeather()
    }
    const newTarget = updated.target_plan?.daily_calories
    if (newTarget && oldTarget && Math.abs(newTarget - oldTarget) >= 50) {
      ElMessage.warning(`每日额度已更新为 ${newTarget} kcal，建议重新生成计划`)
    } else {
      ElMessage.success(cityChanged ? '资料已更新' : '体重已更新')
    }
    await loadTrend()
  } catch (error) {
    ElMessage.error(error.message || '保存失败，请稍后再试')
  } finally {
    savingWeight.value = false
  }
}

async function handleGeneratePlan() {
  if (generatingPlan.value) return
  generatingPlan.value = true
  try {
    plan.value = await generatePlan()
    const warnings = plan.value?.warnings || plan.value?.health_summary?.warnings
    if (warnings?.length) {
      ElMessage.warning(warnings[0])
    } else {
      ElMessage.success('一周食谱已生成')
    }
  } catch (error) {
    ElMessage.error(error.message || '生成失败，请稍后再试')
  } finally {
    generatingPlan.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-stack">
    <section class="hello-row">
      <div>
        <h2>{{ greeting }}，{{ user.userName }}</h2>
        <p>{{ dateText }} · 本周计划进行到第 {{ weekdayIndex + 1 }} 天</p>
      </div>
      <el-button type="primary" @click="router.push('/consult')">
        <el-icon><Camera /></el-icon>
        拍照分析这顿饭
      </el-button>
    </section>

    <section v-if="weather" class="weather-banner">
      <span class="weather-city">{{ weather.city || '当前城市' }}</span>
      <span class="weather-main">
        {{ weather.weather.text }} {{ weather.weather.temp }}℃
        <template v-if="weather.weather.feels_like != null">
          · 体感 {{ weather.weather.feels_like }}℃
        </template>
      </span>
      <span class="weather-tip">{{ weather.advice.message }}</span>
    </section>

    <section v-if="trend" class="weight-reminder" :class="trend.status">
      <div class="weight-reminder-text">
        <strong v-if="trend.status === 'stale'">体重数据已过期</strong>
        <strong v-else-if="trend.status === 'due'">该更新体重了</strong>
        <strong v-else>体重趋势</strong>
        <span>{{ trend.message }}</span>
      </div>
      <el-button
        v-if="trend.status === 'due' || trend.status === 'stale'"
        link
        type="primary"
        @click="scrollToWeight"
      >
        去记录
      </el-button>
    </section>

    <section class="stat-grid">
      <StatTile
        label="今日摄入"
        icon="ForkSpoon"
        :value="consumed.toLocaleString()"
        unit="kcal"
        :note="mealLogs.length
          ? `计划 ${planConsumed.toLocaleString()} + 记录 ${extraCalories.toLocaleString()} kcal`
          : `目标 ${target.toLocaleString()} kcal`"
      >
        <template #extra>
          <div v-if="consumed > 0" class="intake-rice" :title="intakeRiceTitle">
            <span class="intake-rice-row">
              <img v-for="n in intakeRiceServings" :key="n" :src="riceBowlIcon" alt="" />
            </span>
            <span class="intake-rice-text">≈ {{ intakeRiceText }} 碗</span>
          </div>
        </template>
      </StatTile>
      <StatTile
        label="剩余额度"
        icon="Odometer"
        :value="Math.max(remaining, 0).toLocaleString()"
        unit="kcal"
        :note="remaining >= 0 ? '晚餐建议控制在 400 kcal 内' : `今日已超出 ${Math.abs(remaining)} kcal`"
        :note-type="remaining >= 0 ? '' : 'warn'"
      />
      <StatTile
        label="当前体重"
        icon="TrendCharts"
        :value="weight.current"
        unit="kg"
        :note="`目标 ${weight.target} kg`"
      />
      <StatTile
        label="目标体重"
        icon="Aim"
        :value="weight.target"
        unit="kg"
        :note="weightGapNote"
        :note-type="weightGap === 0 ? 'good' : ''"
      />
    </section>

    <div v-if="planOutdated" class="plan-outdated">
      <span>每日额度已按新资料更新为 {{ target }} kcal，当前食谱仍是旧方案。</span>
      <el-button link type="primary" :loading="generatingPlan" @click="handleGeneratePlan">
        重新生成计划
      </el-button>
    </div>

    <section class="grid-2">
      <div class="card">
        <div class="card-head">
          <h3 class="card-title">🔥 热量与营养</h3>
          <span class="card-sub">今日 · 实时汇总</span>
        </div>
        <div class="chart-body">
          <CalorieRing :consumed="consumed" :target="target" />
          <MacroChart :macros="macros" />
        </div>
        <div v-if="targetPlan" class="target-breakdown">
          <div class="target-line">
            {{ targetPlan.goal_label }} · 每日推荐热量摄入 {{ target }} kcal
          </div>
          <div v-if="targetPlan.goal_type === 'lose'" class="target-sub">
            每日推荐热量缺口 {{ targetPlan.deficit }} kcal
            = 每日热量消耗 {{ targetPlan.tdee }} − 推荐热量摄入 {{ target }}
          </div>
          <div v-else-if="targetPlan.goal_type === 'maintain'" class="target-sub">
            维持体重：每日摄入 = 每日热量消耗 {{ targetPlan.tdee }} kcal
          </div>
          <div v-else class="target-sub">
            每日推荐热量盈余 {{ targetPlan.surplus }} kcal
            = 推荐热量摄入 {{ target }} − 每日热量消耗 {{ targetPlan.tdee }}
          </div>
          <div class="target-sub">
            {{ targetPlan.activity_label }} · 预计每周
            {{ targetPlan.weekly_change_kg >= 0 ? '增' : '减' }}
            {{ Math.abs(targetPlan.weekly_change_kg) }} kg
            <template v-if="targetPlan.goal_type !== 'maintain'">
              · 目标 {{ targetPlan.target_date }}
            </template>
          </div>
          <div v-if="targetPlan.capped || targetPlan.floor_applied || targetPlan.goal_mismatch" class="target-warn">
            <template v-if="targetPlan.goal_mismatch">
              目标体重与目标类型不一致，请检查体重目标。
            </template>
            <template v-else>
              目标偏快：已按{{ targetPlan.floor_applied ? '基础代谢下限' : '安全上限' }}调整，
              实际达成约 {{ targetPlan.projected_date }}。
            </template>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3 class="card-title">今日饮食计划</h3>
          <span class="card-sub">{{ today?.day || '—' }}</span>
        </div>

        <div v-if="today" class="meal-list">
          <div v-for="meal in today?.meals || []" :key="meal.meal_type" class="meal-row">
            <span class="meal-time">{{ mealEmoji(meal.meal_type) }} {{ meal.meal_type }}</span>
            <div class="meal-body">
              <div class="meal-name">{{ foodEmoji(meal.dish_name) }} {{ meal.dish_name }}</div>
              <div class="meal-meta">
                蛋白 {{ meal.protein }}g · 碳水 {{ meal.carbs }}g · 脂肪 {{ meal.fat }}g
              </div>
            </div>
            <span class="meal-kcal">{{ meal.calories }}<small>kcal</small></span>
          </div>
        </div>
        <div v-else class="plan-empty">
          <p>还没有本周食谱。生成一份按你的体征定制的 AI 周食谱，约需 1–2 分钟。</p>
          <el-button
            type="primary"
            :loading="generatingPlan"
            @click="handleGeneratePlan"
          >
            {{ generatingPlan ? 'AI 生成中，请耐心等待…' : '生成一周食谱' }}
          </el-button>
        </div>

        <div class="meal-foot">
          <span>
            计划合计 {{ planConsumed.toLocaleString() }} kcal
            <template v-if="mealLogs.length"> · 另记录 +{{ extraCalories.toLocaleString() }}</template>
          </span>
          <router-link to="/meal-plans">查看一周食谱 →</router-link>
        </div>
      </div>
    </section>

    <section class="grid-2 bottom-grid">
      <WeightPanel
        id="weight-panel"
        :current="weight.current"
        :target="weight.target"
        :goal-type="profile?.goal_type || targetPlan?.goal_type || 'lose'"
        :training-intensity="profile?.training_intensity || targetPlan?.training_intensity || 'medium'"
        :activity="activity"
        :target-date="profile?.target_date || targetPlan?.target_date || ''"
        :city="city"
        :loading="savingWeight"
        @save="handleSaveWeight"
      />

      <div class="card quick-card">
        <div class="card-head">
          <h3 class="card-title">接下来做什么</h3>
        </div>

        <div class="quick-list">
          <button type="button" class="quick-item" @click="router.push('/consult')">
            <span class="quick-icon"><el-icon><Camera /></el-icon></span>
            <span class="quick-text">
              <strong>拍照分析这顿饭</strong>
              <small>份量可选，热量实时算</small>
            </span>
            <el-icon class="quick-arrow"><ArrowRight /></el-icon>
          </button>

          <button type="button" class="quick-item" @click="router.push('/meal-plans')">
            <span class="quick-icon"><el-icon><Calendar /></el-icon></span>
            <span class="quick-text">
              <strong>查看一周饮食计划</strong>
              <small>按天查看三餐与营养搭配</small>
            </span>
            <el-icon class="quick-arrow"><ArrowRight /></el-icon>
          </button>

          <button type="button" class="quick-item" @click="router.push('/review')">
            <span class="quick-icon"><el-icon><DataLine /></el-icon></span>
            <span class="quick-text">
              <strong>查看今日热量收支</strong>
              <small>吃与动一起看，别被数字绑架</small>
            </span>
            <el-icon class="quick-arrow"><ArrowRight /></el-icon>
          </button>

          <button type="button" class="quick-item" @click="router.push('/health')">
            <span class="quick-icon"><el-icon><FirstAidKit /></el-icon></span>
            <span class="quick-text">
              <strong>更新体检指标</strong>
              <small>指标越完整，推荐越准确</small>
            </span>
            <el-icon class="quick-arrow"><ArrowRight /></el-icon>
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.target-breakdown {
  margin: 0 20px 16px;
  padding: 10px 12px;
  border-radius: 10px;
  background: #f4faf7;
  border: 1px solid rgba(15, 157, 110, .18);
  font-size: 12px;
  color: #40544b;
}

.target-line {
  font-weight: 600;
  color: #0b6b4d;
}

.target-line span {
  font-weight: 400;
  color: #52655c;
}

.target-sub {
  margin-top: 4px;
  color: #52655c;
}

.target-warn {
  margin-top: 5px;
  font-size: 11.5px;
  color: #a0661c;
}

.plan-outdated {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  border-radius: 12px;
  background: #fff8ec;
  border: 1px solid #f0d7ad;
  font-size: 12.5px;
  color: #8a5a16;
}

.weight-reminder {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  border-radius: 12px;
  background: #f4faf7;
  border: 1px solid rgba(15, 157, 110, .18);
  font-size: 12.5px;
  color: #40544b;
}

.weight-reminder.due {
  background: #fff8ec;
  border-color: #f0d7ad;
  color: #8a5a16;
}

.weight-reminder.stale {
  background: #fdf1ef;
  border-color: #e8c1b8;
  color: #9a4b3d;
}

.weight-reminder-text {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.weight-reminder-text strong {
  font-weight: 700;
}

.weather-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 12px 18px;
  border-radius: 14px;
  background: linear-gradient(120deg, rgba(15, 157, 110, .10), rgba(15, 157, 110, .04));
  border: 1px solid rgba(15, 157, 110, .16);
  font-size: 13px;
}

.weather-city {
  font-weight: 700;
  color: var(--primary, #0f9d6e);
}

.weather-main {
  font-weight: 600;
}

.weather-tip {
  color: var(--muted, #6b7280);
}

.hello-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}

.hello-row h2 {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -.02em;
}

.hello-row p {
  margin-top: 3px;
  font-size: 12.5px;
  color: var(--muted);
}

/* 今日摄入折算成米饭标：和每日复盘同口径，靠碗数给数字一个参照 */
.intake-rice {
  display: flex;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 2px 6px;
}

.intake-rice-row {
  display: flex;
  align-items: flex-end;
  gap: 1px;
}

.intake-rice-row img {
  display: block;
  width: 20px;
  height: auto;
  user-select: none;
  pointer-events: none;
}

.intake-rice-text {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
}

.chart-body {
  display: grid;
  grid-template-columns: 190px 1fr;
  gap: 24px;
  align-items: center;
  padding: 12px 22px 22px;
}

.meal-list {
  padding: 8px 22px 0;
}

.plan-empty {
  margin: 14px 22px 4px;
  padding: 26px 20px;
  border: 1px dashed var(--line);
  border-radius: var(--radius-sm);
  text-align: center;
}

.plan-empty p {
  margin: 0 0 14px;
  font-size: 13px;
  color: var(--muted);
}


.meal-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px dashed var(--line);
}

.meal-row:last-child {
  border-bottom: 0;
}

.meal-time {
  width: 52px;
  flex: none;
  white-space: nowrap;
  font-size: 12px;
  color: var(--muted);
}

.meal-body {
  flex: 1;
  min-width: 0;
}

.meal-name {
  font-size: 13.5px;
  font-weight: 550;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.meal-meta {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--muted);
}

.meal-kcal {
  flex: none;
  font-size: 14px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.meal-kcal small {
  margin-left: 2px;
  font-size: 10px;
  font-weight: 500;
  color: var(--muted);
}

.meal-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 4px;
  padding: 12px 22px 18px;
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
}

.meal-foot a {
  color: var(--primary);
  font-weight: 600;
}

.bottom-grid {
  grid-template-columns: 1fr 1.35fr;
}

.quick-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 18px 18px;
}

.quick-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: transparent;
  color: inherit;
  font-family: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color .18s ease, background .18s ease;
}

.quick-item:hover {
  border-color: var(--primary);
  background: #f6fbf8;
}

.quick-icon {
  width: 34px;
  height: 34px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 16px;
}

.quick-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.quick-text strong {
  font-size: 13px;
  font-weight: 600;
}

.quick-text small {
  margin-top: 1px;
  font-size: 11.5px;
  color: var(--muted);
}

.quick-arrow {
  margin-left: auto;
  color: #a9bbb0;
  flex: none;
}

@media (max-width: 1100px) {
  .bottom-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .hello-row {
    flex-direction: column;
    align-items: flex-start;
  }

  .intake-rice-row img {
    width: 16px;
  }

  .chart-body {
    grid-template-columns: 1fr;
    gap: 16px;
    padding: 12px 16px 18px;
  }

  .meal-list {
    padding: 8px 16px 0;
  }

  .meal-foot {
    padding: 12px 16px 16px;
  }

  .quick-list {
    padding: 12px 14px 16px;
  }
}
</style>
