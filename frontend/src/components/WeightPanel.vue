<script setup>
import { computed, reactive, watch } from 'vue'
import { CITY_OPTIONS } from '../constants/cities'

const props = defineProps({
  current: { type: Number, default: 62 },
  target: { type: Number, default: 58 },
  goalType: { type: String, default: 'lose' },
  trainingIntensity: { type: String, default: 'medium' },
  activity: { type: String, default: 'light' },
  targetDate: { type: String, default: '' },
  city: { type: String, default: '' },
  loading: { type: Boolean, default: false }
})

const emit = defineEmits(['save'])

const form = reactive({
  current: props.current,
  target: props.target,
  goal_type: props.goalType,
  training_intensity: props.trainingIntensity,
  activity: props.activity,
  target_date: props.targetDate,
  city: props.city
})

watch(
  () => [props.current, props.target, props.goalType, props.trainingIntensity, props.activity, props.targetDate, props.city],
  ([current, target, goalType, trainingIntensity, activity, targetDate, city]) => {
    form.current = current
    form.target = target
    form.goal_type = goalType
    form.training_intensity = trainingIntensity
    form.activity = activity
    form.target_date = targetDate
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
    goal_type: form.goal_type,
    training_intensity: form.goal_type === 'gain_muscle' ? form.training_intensity : null,
    activity_level: form.activity,
    target_date: form.target_date || null,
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
        <span class="field-label">体重目标</span>
        <div class="field-input city-input">
          <el-select v-model="form.goal_type" style="width: 150px">
            <el-option label="减脂" value="lose" />
            <el-option label="维持体重" value="maintain" />
            <el-option label="增肌" value="gain_muscle" />
            <el-option label="增重" value="gain_weight" />
          </el-select>
        </div>
      </label>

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

      <label class="weight-field">
        <span class="field-label">活动水平</span>
        <div class="field-input city-input">
          <el-select v-model="form.activity" style="width: 150px">
            <el-option label="久坐" value="sedentary" />
            <el-option label="轻活动" value="light" />
            <el-option label="中等活动" value="moderate" />
            <el-option label="高活动" value="high" />
          </el-select>
        </div>
      </label>

      <label v-if="form.goal_type === 'gain_muscle'" class="weight-field">
        <span class="field-label">训练强度</span>
        <div class="field-input city-input">
          <el-select v-model="form.training_intensity" style="width: 150px">
            <el-option label="低强度" value="low" />
            <el-option label="中等强度" value="medium" />
            <el-option label="高强度" value="high" />
          </el-select>
        </div>
      </label>

      <label v-if="form.goal_type !== 'maintain'" class="weight-field">
        <span class="field-label">目标日期</span>
        <div class="field-input city-input">
          <el-date-picker
            v-model="form.target_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择目标日期"
            style="width: 150px"
          />
        </div>
      </label>
    </div>

    <div class="weight-summary">{{ gapText }}</div>

    <div class="weight-foot">
      <span class="hint">修改后点保存，额度与预计日期会重算</span>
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
