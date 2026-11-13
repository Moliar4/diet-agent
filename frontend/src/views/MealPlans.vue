<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { generateMealPlan, getMealPlans } from '../api/reference'
import { useUserStore } from '../stores/user'

const user = useUserStore()
const router = useRouter()
const userId = computed(() => user.userId || 1)

const loading = ref(true)
const generating = ref(false)
const plans = ref([])

function formatDate(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

function issuesOf(plan) {
  return plan.health_summary?.issues || []
}

function goalOf(plan) {
  return plan.nutrition_goals?.daily_calories || 1400
}

async function load() {
  loading.value = true
  try {
    plans.value = await getMealPlans(userId.value)
  } catch (error) {
    ElMessage.error(error.message || '食谱列表加载失败')
  } finally {
    loading.value = false
  }
}

async function handleGenerate() {
  if (generating.value) return
  generating.value = true
  try {
    const plan = await generateMealPlan(userId.value, 'AI 智能周食谱')
    ElMessage.success('新的周食谱已生成')
    router.push(`/meal-plans/${plan.id}`)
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
        <span class="hero-eyebrow">食谱库 · 共 {{ plans.length }} 份</span>
        <h2>每餐给 3 个选择，7 天不重样。</h2>
        <p class="hero-desc">
          根据体检指标和口味偏好生成，点开任意一份查看每天三餐的完整推荐与营养目标。
        </p>
        <div class="hero-meta">
          <span class="pill">7 天 × 3 餐</span>
          <span class="pill">每餐 3 个推荐</span>
          <span class="pill pending">可随时重新生成</span>
        </div>
      </div>

      <el-button type="primary" size="large" :loading="generating" @click="handleGenerate">
        <el-icon><MagicStick /></el-icon>
        生成新食谱
      </el-button>
    </section>

    <section class="card list-card">
      <div class="card-head">
        <div>
          <h3 class="card-title">历史食谱</h3>
          <p class="list-sub">按生成时间排序，点击进入详情</p>
        </div>
        <span class="list-count">{{ plans.length }} 份</span>
      </div>

      <div v-if="plans.length" class="plan-list">
        <button
          v-for="(plan, index) in plans"
          :key="plan.id"
          type="button"
          class="plan-row"
          :style="{ '--delay': `${index * 40}ms` }"
          @click="router.push(`/meal-plans/${plan.id}`)"
        >
          <span class="plan-mark">
            <b>7</b>
            <small>天</small>
          </span>

          <span class="plan-main">
            <span class="plan-head">
              <strong>{{ plan.title }}</strong>
              <span class="pill">{{ goalOf(plan).toLocaleString() }} kcal / 天</span>
            </span>
            <span class="plan-summary">
              {{ plan.health_summary?.summary || '按你的体征与偏好生成的均衡周食谱。' }}
            </span>
            <span class="plan-foot">
              <span v-for="issue in issuesOf(plan)" :key="issue" class="pill warn">{{ issue }}</span>
              <span class="plan-date">生成于 {{ formatDate(plan.created_at) }}</span>
            </span>
          </span>

          <span class="plan-arrow">
            <el-icon><ArrowRight /></el-icon>
          </span>
        </button>
      </div>

      <el-empty v-else description="还没有生成过食谱">
        <el-button type="primary" @click="handleGenerate">生成第一份食谱</el-button>
      </el-empty>
    </section>
  </div>
</template>

<style scoped>
.plan-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  padding: 26px 30px;
  background:
    radial-gradient(640px 240px at 88% -10%, rgba(15, 157, 110, .14), transparent 68%),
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
  margin-top: 9px;
  font-size: 23px;
  font-weight: 700;
  line-height: 1.4;
  letter-spacing: -.02em;
}

.hero-desc {
  max-width: 560px;
  margin-top: 7px;
  font-size: 12.8px;
  color: var(--muted);
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.list-card {
  padding-bottom: 8px;
}

.list-sub {
  margin-top: 2px;
  font-size: 12px;
  color: var(--muted);
}

.list-count {
  font-size: 12px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.plan-list {
  display: flex;
  flex-direction: column;
  padding: 8px 14px 14px;
}

.plan-row {
  display: grid;
  grid-template-columns: 62px 1fr 34px;
  align-items: center;
  gap: 18px;
  width: 100%;
  padding: 18px 14px;
  border: 0;
  border-bottom: 1px solid var(--line);
  border-radius: 14px;
  background: transparent;
  text-align: left;
  cursor: pointer;
  font-family: inherit;
  color: inherit;
  transition: background .18s ease, transform .18s ease;
  animation: row-in .4s ease both;
  animation-delay: var(--delay);
}

.plan-row:last-child {
  border-bottom-color: transparent;
}

.plan-row:hover {
  background: #f7fbf9;
  transform: translateX(3px);
}

.plan-row:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.plan-mark {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 2px;
  width: 62px;
  height: 62px;
  border-radius: 18px 18px 18px 6px;
  background: var(--primary-soft);
  color: var(--primary-ink);
}

.plan-mark b {
  font-size: 26px;
  font-weight: 750;
  line-height: 62px;
  letter-spacing: -.03em;
}

.plan-mark small {
  font-size: 11px;
  font-weight: 600;
}

.plan-main {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.plan-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.plan-head strong {
  font-size: 15.5px;
  font-weight: 680;
  letter-spacing: -.01em;
}

.plan-summary {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.55;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.plan-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 10px;
  margin-top: 2px;
}

.plan-date {
  font-size: 11px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.plan-arrow {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--bg);
  color: var(--primary-ink);
  transition: background .18s ease, transform .18s ease;
}

.plan-row:hover .plan-arrow {
  background: var(--primary);
  color: #fff;
  transform: translateX(2px);
}

@keyframes row-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .plan-row,
  .plan-arrow {
    animation: none;
    transition: none;
  }
}

@media (max-width: 760px) {
  .plan-hero {
    flex-direction: column;
    align-items: flex-start;
    padding: 22px 18px;
  }

  .plan-row {
    grid-template-columns: 50px 1fr;
    gap: 12px;
    padding: 15px 8px;
  }

  .plan-mark {
    width: 50px;
    height: 50px;
    border-radius: 14px 14px 14px 5px;
  }

  .plan-mark b {
    font-size: 21px;
    line-height: 50px;
  }

  .plan-arrow {
    display: none;
  }
}
</style>
