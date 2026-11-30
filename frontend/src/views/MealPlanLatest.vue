<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMealPlans } from '../api/reference'
import { useUserStore } from '../stores/user'
import { readLastPlanId, rememberLastPlan } from '../utils/planNav'

const router = useRouter()
const user = useUserStore()

// 侧栏「食谱详情」没有具体 id：优先回到上次看过的那份，
// 其次打开最新一份，一份都没有就去「智能食谱」页生成。
onMounted(async () => {
  const lastId = readLastPlanId()
  try {
    const plans = await getMealPlans(user.userId)
    const list = Array.isArray(plans) ? plans : []
    if (lastId && list.some((p) => p.id === lastId)) {
      return router.replace(`/meal-plans/${lastId}`)
    }
    if (list.length) {
      const newest = list.reduce((a, b) => (a.id > b.id ? a : b))
      rememberLastPlan(newest.id)
      return router.replace(`/meal-plans/${newest.id}`)
    }
  } catch {
    /* 列表拉取失败时，退回到已记住的 id 再试一次 */
    if (lastId) return router.replace(`/meal-plans/${lastId}`)
  }
  router.replace('/meal-plans')
})
</script>

<template>
  <div class="plan-latest">正在打开食谱…</div>
</template>

<style scoped>
.plan-latest {
  padding: 48px 0;
  text-align: center;
  color: var(--muted);
  font-size: 14px;
}
</style>
