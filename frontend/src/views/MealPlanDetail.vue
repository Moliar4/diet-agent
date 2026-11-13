<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getMealPlanDetail } from '../api/reference'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const plan = ref(null)
const activeDay = ref('')
const picked = ref({})

const goals = computed(() => plan.value?.nutrition_goals || {})
const issues = computed(() => plan.value?.health_summary?.issues || [])
const target = computed(() => goals.value.daily_calories || 1400)

const selectedDay = computed(() => {
  const days = plan.value?.days || []
  return days.find((day) => day.day === activeDay.value) || days[0] || null
})

function todayName() {
  const index = (new Date().getDay() + 6) % 7
  return plan.value?.days?.[index]?.day || plan.value?.days?.[0]?.day || '周一'
}

function pickedIndex(day, meal) {
  const key = `${day.day}-${meal.meal_type}`
  return picked.value[key] ?? 0
}

function pick(day, meal, index) {
  picked.value = { ...picked.value, [`${day.day}-${meal.meal_type}`]: index }
}

function dayTotal(day) {
  if (!day) return 0
  return day.meals.reduce((sum, meal) => {
    const option = meal.options?.[pickedIndex(day, meal)]
    return sum + (option?.calories || 0)
  }, 0)
}

function formatDate(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function load() {
  loading.value = true
  try {
    plan.value = await getMealPlanDetail(route.params.id)
    activeDay.value = todayName()
    picked.value = {}
  } catch (error) {
    ElMessage.error(error.message || '食谱加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-stack">
    <button type="button" class="back-link" @click="router.push('/meal-plans')">
      <el-icon><ArrowLeft /></el-icon>
      返回食谱列表
    </button>

    <template v-if="plan">
      <section class="card detail-hero">
        <div class="hero-copy">
          <span class="hero-eyebrow">7 天 · 21 餐 · 63 个推荐</span>
          <h2>{{ plan.title }}</h2>
          <p class="hero-desc">
            {{ plan.health_summary?.summary || '按你的体征与口味偏好生成的均衡周食谱。' }}
          </p>
          <div class="hero-meta">
            <span class="pill pending">生成于 {{ formatDate(plan.created_at) }}</span>
            <span v-for="issue in issues" :key="issue" class="pill warn">{{ issue }}</span>
          </div>
        </div>

        <div class="goal-grid">
          <div class="goal-item">
            <span>每日热量</span>
            <strong>{{ target.toLocaleString() }}<small>kcal</small></strong>
          </div>
          <div class="goal-item">
            <span>蛋白质</span>
            <strong>{{ goals.protein_g || '—' }}<small>g</small></strong>
          </div>
          <div class="goal-item">
            <span>碳水</span>
            <strong>{{ goals.carbs_g || '—' }}<small>g</small></strong>
          </div>
          <div class="goal-item">
            <span>脂肪</span>
            <strong>{{ goals.fat_g || '—' }}<small>g</small></strong>
          </div>
        </div>
      </section>

      <section class="card day-card">
        <el-tabs v-model="activeDay" class="day-tabs">
          <el-tab-pane v-for="day in plan.days" :key="day.day" :label="day.day" :name="day.day">
            <div class="day-head">
              <div class="day-total">
                <span>按当前选择</span>
                <b>{{ dayTotal(day).toLocaleString() }}</b>
                <span>kcal / 目标 {{ target.toLocaleString() }}</span>
              </div>
              <span class="pill" :class="{ warn: dayTotal(day) > target }">
                {{ dayTotal(day) > target ? `超出 ${dayTotal(day) - target} kcal` : '在目标内' }}
              </span>
            </div>

            <div class="meal-sections">
              <section v-for="meal in day.meals" :key="meal.meal_type" class="meal-section">
                <div class="meal-head">
                  <h3>{{ meal.meal_type }}</h3>
                  <span class="meal-hint">3 选 1，点击切换</span>
                </div>

                <div class="option-grid">
                  <button
                    v-for="(option, index) in meal.options"
                    :key="option.dish_name"
                    type="button"
                    class="option-card"
                    :class="{
                      picked: pickedIndex(day, meal) === index,
                      recommended: index === 0
                    }"
                    @click="pick(day, meal, index)"
                  >
                    <span class="option-top">
                      <span class="option-badge">
                        {{ index === 0 ? '推荐' : option.tags?.[0] || `备选 ${index}` }}
                      </span>
                      <span v-if="pickedIndex(day, meal) === index" class="option-check">
                        <el-icon><Select /></el-icon>
                      </span>
                    </span>

                    <strong class="option-name">{{ option.dish_name }}</strong>

                    <span class="option-kcal">
                      {{ option.calories }}<small>kcal</small>
                    </span>

                    <span class="option-macros">
                      蛋白 {{ option.protein }}g · 碳水 {{ option.carbs }}g · 脂肪 {{ option.fat }}g
                    </span>
                  </button>
                </div>
              </section>
            </div>
          </el-tab-pane>
        </el-tabs>
      </section>

      <section v-if="plan.shopping_list?.length" class="card shopping-card">
        <div class="shopping-head">
          <h3>本周购物清单</h3>
          <span>按 7 天三餐自动汇总，采购时可按实际库存增减</span>
        </div>
        <div class="shopping-grid">
          <div
            v-for="group in plan.shopping_list"
            :key="group.category"
            class="shopping-group"
          >
            <h4>{{ group.category }}</h4>
            <ul>
              <li v-for="(item, index) in group.items" :key="`${item.name}-${index}`">
                <span>{{ item.name }}</span>
                <em>{{ item.amount }}</em>
              </li>
            </ul>
          </div>
        </div>
      </section>
    </template>

    <el-empty v-else-if="!loading" description="没有找到这份食谱">
      <el-button type="primary" @click="router.push('/meal-plans')">返回列表</el-button>
    </el-empty>
  </div>
</template>

<style scoped>
.back-link {
  display: inline-flex;
  align-items: center;
  align-self: flex-start;
  gap: 5px;
  padding: 4px 2px;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-family: inherit;
  font-size: 12.5px;
  cursor: pointer;
}

.back-link:hover {
  color: var(--primary-ink);
}

.detail-hero {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  align-items: center;
  gap: 30px;
  padding: 26px 30px;
  background:
    radial-gradient(620px 220px at 92% -20%, rgba(15, 157, 110, .12), transparent 70%),
    var(--surface);
}

.hero-eyebrow {
  font-size: 11px;
  letter-spacing: .14em;
  color: var(--muted);
}

.hero-copy h2 {
  margin-top: 8px;
  font-size: 24px;
  font-weight: 720;
  letter-spacing: -.02em;
}

.hero-desc {
  max-width: 620px;
  margin-top: 6px;
  font-size: 12.8px;
  line-height: 1.65;
  color: var(--muted);
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 13px;
}

.goal-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--line);
}

.goal-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 13px 16px;
  background: #fbfdfc;
}

.goal-item span {
  font-size: 11px;
  color: var(--muted);
}

.goal-item strong {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}

.goal-item small {
  margin-left: 2px;
  font-size: 10.5px;
  font-weight: 500;
  color: var(--muted);
}

.day-card {
  padding: 10px 26px 24px;
}

.day-tabs :deep(.el-tabs__header) {
  margin-bottom: 16px;
}

.day-tabs :deep(.el-tabs__item) {
  font-size: 13px;
  font-weight: 550;
}

.day-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 2px 0 18px;
  border-bottom: 1px dashed var(--line);
}

.day-total {
  display: flex;
  align-items: baseline;
  gap: 7px;
  font-size: 12px;
  color: var(--muted);
}

.day-total b {
  font-size: 21px;
  font-weight: 720;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.meal-sections {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding-top: 18px;
}

.meal-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 10px;
}

.meal-head h3 {
  font-size: 14.5px;
  font-weight: 680;
}

.meal-hint {
  font-size: 11px;
  color: var(--muted);
}

.option-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.option-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  padding: 13px 14px 14px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #fbfdfc;
  text-align: left;
  font-family: inherit;
  color: inherit;
  cursor: pointer;
  transition: border-color .16s ease, background .16s ease, transform .16s ease;
}

.option-card:hover {
  border-color: #b7dfce;
  transform: translateY(-1px);
}

.option-card:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.option-card.picked {
  border-color: var(--primary);
  background: #f4fbf8;
  box-shadow: 0 0 0 1px var(--primary) inset;
}

.option-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 18px;
}

.option-badge {
  padding: 0 7px;
  border-radius: 99px;
  background: var(--bg);
  color: var(--muted);
  font-size: 10.5px;
  line-height: 18px;
}

.option-card.recommended .option-badge {
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-weight: 600;
}

.option-check {
  display: grid;
  place-items: center;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  font-size: 11px;
}

.option-name {
  margin-top: 2px;
  font-size: 13.5px;
  font-weight: 650;
  line-height: 1.5;
}

.option-kcal {
  margin-top: 1px;
  font-size: 23px;
  font-weight: 720;
  letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}

.option-kcal small {
  margin-left: 3px;
  font-size: 10.5px;
  font-weight: 500;
  color: var(--muted);
}

.option-macros {
  margin-top: 3px;
  font-size: 11px;
  line-height: 1.5;
  color: var(--muted);
}

.shopping-card {
  padding: 22px 26px 24px;
}

.shopping-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px dashed var(--line);
}

.shopping-head h3 {
  font-size: 15px;
  font-weight: 680;
}

.shopping-head span {
  font-size: 11.5px;
  color: var(--muted);
}

.shopping-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  padding-top: 16px;
}

.shopping-group h4 {
  margin-bottom: 8px;
  font-size: 12px;
  font-weight: 650;
  color: var(--primary-ink);
}

.shopping-group ul {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.shopping-group li {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
}

.shopping-group em {
  flex-shrink: 0;
  font-style: normal;
  font-size: 10.5px;
  color: var(--muted);
}

@media (max-width: 1000px) {
  .shopping-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 1000px) {
  .detail-hero {
    grid-template-columns: 1fr;
    gap: 20px;
  }

  .option-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .detail-hero {
    padding: 20px 18px;
  }

  .day-card {
    padding: 8px 14px 18px;
  }

  .day-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
  }

  .shopping-card {
    padding: 18px 16px;
  }

  .shopping-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }

  .shopping-grid {
    grid-template-columns: 1fr;
  }
}
</style>
