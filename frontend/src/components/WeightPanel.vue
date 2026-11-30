<script setup>
import { computed, reactive, watch } from 'vue'
import { CITY_OPTIONS } from '../constants/cities'

const props = defineProps({
  current: { type: Number, default: 62 },
  target: { type: Number, default: 58 },
  city: { type: String, default: '' },
  loading: { type: Boolean, default: false }
})

const emit = defineEmits(['save'])

const form = reactive({
  current: props.current,
  target: props.target,
  city: props.city
})

watch(
  () => [props.current, props.target, props.city],
  ([current, target, city]) => {
    form.current = current
    form.target = target
    form.city = city
  }
)

const gap = computed(() => Number(form.current) - Number(form.target))

const gapText = computed(() => {
  if (!Number.isFinite(gap.value)) return '请填写当前和目标体重'
  if (gap.value === 0) return '已达到目标体重'
  return gap.value > 0
    ? `距离目标还需减 ${gap.value.toFixed(1)} kg`
    : `距离目标还需增 ${Math.abs(gap.value).toFixed(1)} kg`
})

function save() {
  if (!Number.isFinite(form.current) || !Number.isFinite(form.target)) return
  emit('save', {
    current: Number(form.current),
    target: Number(form.target),
    city: (form.city || '').trim()
  })
}
</script>

<template>
  <div class="card">
    <div class="card-head">
      <h3 class="card-title">体重目标</h3>
      <span class="card-sub">手动记录</span>
    </div>

    <div class="weight-body">
      <label class="weight-field">
        <span class="field-label">当前体重</span>
        <div class="field-input">
          <el-input-number
            v-model="form.current"
            :min="20"
            :max="300"
            :step="0.1"
            :precision="1"
            controls-position="right"
          />
          <span class="unit">kg</span>
        </div>
      </label>

      <label class="weight-field">
        <span class="field-label">目标体重</span>
        <div class="field-input">
          <el-input-number
            v-model="form.target"
            :min="20"
            :max="300"
            :step="0.1"
            :precision="1"
            controls-position="right"
          />
          <span class="unit">kg</span>
        </div>
      </label>

      <label class="weight-field">
        <span class="field-label">所在城市</span>
        <div class="field-input city-input">
          <el-select
            v-model="form.city"
            filterable
            allow-create
            default-first-option
            clearable
            placeholder="选择或输入城市"
          >
            <el-option v-for="c in CITY_OPTIONS" :key="c" :label="c" :value="c" />
          </el-select>
        </div>
      </label>
    </div>

    <div class="weight-summary">{{ gapText }}</div>

    <div class="weight-foot">
      <span class="hint">城市用于个性化运动天气建议</span>
      <el-button type="primary" size="small" :loading="loading" @click="save">
        保存
      </el-button>
    </div>
  </div>
</template>

<style scoped>
.weight-body {
  display: grid;
  gap: 12px;
  padding: 14px 22px 4px;
}

.weight-field {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 13px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.field-label {
  font-size: 13px;
  font-weight: 550;
}

.field-input {
  display: flex;
  align-items: center;
  gap: 8px;
}

.field-input :deep(.el-input-number) {
  width: 118px;
}

.field-input.city-input :deep(.el-select) {
  width: 150px;
}

.unit {
  width: 20px;
  font-size: 11.5px;
  color: var(--muted);
}

.weight-summary {
  padding: 10px 22px 0;
  font-size: 12px;
  color: var(--primary-ink);
}

.weight-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 22px 18px;
}

.hint {
  font-size: 11.5px;
  color: var(--muted);
}

@media (max-width: 760px) {
  .weight-body {
    padding: 12px 16px 4px;
  }

  .weight-summary {
    padding: 10px 16px 0;
  }

  .weight-foot {
    padding: 10px 16px 16px;
  }
}
</style>
