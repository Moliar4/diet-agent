<script setup>
defineProps({
  data: {
    type: Object,
    default: () => ({ weight: 0, steps: 0, last_sync_time: '' })
  },
  loading: { type: Boolean, default: false }
})

defineEmits(['sync'])
</script>

<template>
  <div class="card">
    <div class="card-head">
      <h3 class="card-title">IoT 设备同步</h3>
      <span class="card-sub">静默同步中</span>
    </div>

    <div class="iot-body">
      <div class="device">
        <span class="device-icon"><el-icon><Odometer /></el-icon></span>
        <div class="device-info">
          <div class="device-name">体脂秤</div>
          <div class="device-meta">自动同步体重数据</div>
        </div>
        <span class="device-val">{{ data.weight }} <small>kg</small></span>
      </div>

      <div class="device">
        <span class="device-icon"><el-icon><Watch /></el-icon></span>
        <div class="device-info">
          <div class="device-name">智能手环</div>
          <div class="device-meta">自动同步步数数据</div>
        </div>
        <span class="device-val">{{ Number(data.steps || 0).toLocaleString() }} <small>步</small></span>
      </div>
    </div>

    <div class="iot-foot">
      <span class="sync-time">上次同步：{{ data.last_sync_time || '—' }}</span>
      <el-button size="small" plain :loading="loading" @click="$emit('sync')">
        立即同步
      </el-button>
    </div>
  </div>
</template>

<style scoped>
.iot-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 22px 6px;
}

.device {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 10px 13px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.device-icon {
  width: 32px;
  height: 32px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: var(--radius-sm);
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 16px;
}

.device-info {
  min-width: 0;
}

.device-name {
  font-size: 13px;
  font-weight: 550;
}

.device-meta {
  font-size: 11.5px;
  color: var(--muted);
}

.device-val {
  margin-left: auto;
  font-size: 14px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.device-val small {
  font-size: 11px;
  font-weight: 500;
  color: var(--muted);
}

.iot-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 22px 18px;
}

.sync-time {
  font-size: 11.5px;
  color: var(--muted);
}

@media (max-width: 760px) {
  .iot-body {
    padding: 12px 16px 6px;
  }

  .iot-foot {
    padding: 10px 16px 16px;
  }
}
</style>
