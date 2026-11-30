<script setup>
import { ref, watch } from 'vue'
import UnitBadge from './UnitBadge.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false }
})

const emit = defineEmits(['update:modelValue', 'confirm'])

const selected = ref(1)

const options = [
  {
    value: 0.6,
    title: '小份 / 半份',
    fist: '半拳',
    palm: '半掌',
    hint: '轻食、减量'
  },
  {
    value: 1.0,
    title: '标准份',
    fist: '一拳',
    palm: '一掌',
    hint: '最常用'
  },
  {
    value: 1.4,
    title: '大份 / 加量',
    fist: '一拳半',
    palm: '一掌半',
    hint: '聚餐、加餐'
  }
]

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) selected.value = 1
  }
)

function close() {
  emit('update:modelValue', false)
}

function confirm() {
  emit('confirm', selected.value)
  close()
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    title="这份吃了多少？"
    width="540px"
    align-center
    @update:model-value="emit('update:modelValue', $event)"
  >
    <p class="dialog-tip">
      不用称重：主食看拳头，蛋白看掌心，蔬菜看捧。选最接近的一档即可。
    </p>

    <div class="portion-options">
      <button
        v-for="option in options"
        :key="option.value"
        type="button"
        class="portion-card"
        :class="{ active: selected === option.value }"
        @click="selected = option.value"
      >
        <span class="portion-hint">{{ option.hint }}</span>
        <span class="portion-title">{{ option.title }}</span>
        <span class="portion-factor">× {{ option.value.toFixed(1) }}</span>
        <span class="portion-units">
          <UnitBadge unit="fist" /> {{ option.fist }}
          <span class="unit-sep">·</span>
          <UnitBadge unit="palm" /> {{ option.palm }}
        </span>
      </button>
    </div>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" @click="confirm">开始分析</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.dialog-tip {
  margin: -4px 0 16px;
  font-size: 12.5px;
  color: var(--muted);
}

.portion-options {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.portion-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 3px;
  padding: 14px 14px 13px;
  border: 1.5px solid var(--line);
  border-radius: 14px;
  background: var(--surface);
  text-align: left;
  cursor: pointer;
  font-family: inherit;
  color: inherit;
  transition: border-color .18s ease, background .18s ease;
}

.portion-card:hover {
  border-color: var(--primary);
}

.portion-card.active {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.portion-hint {
  font-size: 10.5px;
  color: var(--muted);
}

.portion-title {
  font-size: 14px;
  font-weight: 650;
}

.portion-factor {
  font-size: 21px;
  font-weight: 700;
  color: var(--primary-ink);
  letter-spacing: -.02em;
}

.portion-units {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-top: 2px;
  font-size: 11px;
  color: var(--muted);
}

.unit-sep {
  margin: 0 1px;
  color: #c3d2c9;
}

@media (max-width: 640px) {
  .portion-options {
    grid-template-columns: 1fr;
  }
}
</style>
