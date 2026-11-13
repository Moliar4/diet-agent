<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { generatePlan, getLatestPlan } from '../api/plan'

const loading = ref(true)
const generating = ref(false)
const plan = ref(null)
const activeDay = ref('周一')

const target = computed(() => plan.value?.target_calories || 1400)

const todayName = () => {
  const idx = (new Date().getDay() + 6) % 7
  return plan.value?.days?.[idx]?.day || plan.value?.days?.[0]?.day || '周一'
}

function dayTotal(day) {
  return day.meals.reduce((sum, meal) => sum + meal.calories, 0)
}

async function load() {
  loading.value = true
  try {
    plan.value = await getLatestPlan()
    activeDay.value = todayName()
  } catch (error) {
    ElMessage.error(error.message || '计划加载失败')
  } finally {
    loading.value = false
  }
}

async function handleGenerate() {
  if (generating.value) return
  generating.value = true
  try {
    plan.value = await generatePlan()
    activeDay.value = todayName()
    ElMessage.success('新的周计划已生成')
  } catch (error) {
    ElMessage.error(error.message || '生成失败，请稍后再试')
  } finally {
    generating.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-stack">
    <section class="card plan-hero">
      <div class="hero-copy">
        <span class="hero-eyebrow">本周计划 · {{ plan?.week_start || '—' }} 起</span>
        <h2>{{ plan?.summary || '根据你的体征与口味，生成一份能坚持下去的周食谱。' }}</h2>
        <div class="hero-meta">
          <span class="pill">目标 {{ target.toLocaleString() }} kcal / 天</span>
          <span v-if="plan" class="hero-total">
            共 {{ plan.days.length }} 天 · {{ plan.days.length * 3 }} 餐
          </span>
        </div>
      </div>

      <el-button type="primary" size="large" :loading="generating" @click="handleGenerate">
        <el-icon><MagicStick /></el-icon>
        生成新计划
      </el-button>
    </section>

    <section v-if="plan" class="card plan-card">
      <el-tabs v-model="activeDay" class="day-tabs">
        <el-tab-pane
          v-for="day in plan.days"
          :key="day.day"
          :label="day.day"
          :name="day.day"
        >
          <div class="day-head">
            <span>当日合计 <b>{{ dayTotal(day).toLocaleString() }}</b> kcal</span>
            <span class="pill" :class="{ warn: dayTotal(day) > target }">
              {{ dayTotal(day) > target ? `超出 ${dayTotal(day) - target} kcal` : '在目标内' }}
            </span>
          </div>

          <div class="meal-grid">
            <article v-for="meal in day.meals" :key="meal.meal_type" class="meal-block">
              <div class="meal-type">{{ meal.meal_type }}</div>
              <h3 class="meal-dish">{{ meal.dish_name }}</h3>
              <div class="meal-kcal">
                {{ meal.calories }}<small>kcal</small>
              </div>
              <div class="macro-row">
                <span>蛋白 {{ meal.protein }}g</span>
                <span>碳水 {{ meal.carbs }}g</span>
                <span>脂肪 {{ meal.fat }}g</span>
              </div>
            </article>
          </div>
        </el-tab-pane>
      </el-tabs>
    </section>

    <el-empty v-else description="还没有生成过计划">
      <el-button type="primary" @click="handleGenerate">生成计划</el-button>
    </el-empty>
  </div>
</template>

<style scoped>
.plan-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
  background:
    radial-gradient(700px 220px at 85% 0%, rgba(15, 157, 110, .1), transparent 70%),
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
  font-size: 18px;
  font-weight: 650;
  line-height: 1.6;
  letter-spacing: -.01em;
}

.hero-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
}

.hero-total {
  font-size: 12px;
  color: var(--muted);
}

.plan-card {
  padding: 10px 24px 22px;
}

.day-tabs :deep(.el-tabs__header) {
  margin-bottom: 18px;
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
  padding: 2px 0 16px;
  font-size: 13px;
  color: var(--muted);
}

.day-head b {
  font-size: 19px;
  font-weight: 700;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.meal-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.meal-block {
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #fbfdfc;
}

.meal-type {
  font-size: 11px;
  letter-spacing: .1em;
  color: var(--muted);
}

.meal-dish {
  margin: 5px 0 10px;
  font-size: 15px;
  font-weight: 650;
  line-height: 1.5;
}

.meal-kcal {
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}

.meal-kcal small {
  margin-left: 3px;
  font-size: 11px;
  font-weight: 500;
  color: var(--muted);
}

.macro-row {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 11.5px;
  color: var(--muted);
}

@media (max-width: 900px) {
  .plan-hero {
    flex-direction: column;
    align-items: flex-start;
    padding: 20px 18px;
  }

  .meal-grid {
    grid-template-columns: 1fr;
  }

  .plan-card {
    padding: 8px 14px 18px;
  }
}
</style>
