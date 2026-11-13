<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="not-found">
    <div class="code">404</div>
    <h2>这个页面不存在</h2>
    <p>链接可能已经失效，回到今日概览继续你的饮食计划。</p>
    <div class="actions">
      <el-button type="primary" @click="router.push('/dashboard')">回到今日概览</el-button>
      <el-button text @click="router.back()">返回上一页</el-button>
    </div>
  </div>
</template>

<style scoped>
.not-found {
  min-height: 60vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 20px;
}

.code {
  font-size: 84px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -.05em;
  color: var(--primary-soft);
  -webkit-text-stroke: 2px var(--primary);
}

.not-found h2 {
  margin-top: 18px;
  font-size: 20px;
  font-weight: 700;
}

.not-found p {
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--muted);
}

.actions {
  display: flex;
  gap: 10px;
  margin-top: 22px;
}
</style>
