<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  unit: { type: String, default: '' },
  note: { type: String, default: '' },
  noteType: { type: String, default: '' },
  icon: { type: String, default: 'Odometer' }
})
</script>

<template>
  <div class="card stat-card">
    <div class="stat-label">
      <el-icon><component :is="icon" /></el-icon>
      {{ label }}
    </div>
    <div class="stat-value">
      {{ value }}<span class="stat-unit">{{ unit }}</span>
    </div>
    <div v-if="$slots.extra" class="stat-extra">
      <slot name="extra" />
    </div>
    <div v-if="note" class="stat-note" :class="noteType">{{ note }}</div>
  </div>
</template>

<style scoped>
.stat-extra {
  margin-top: 6px;
}
</style>
