<script setup>
import { exerciseEmoji } from '../utils/emoji'

defineProps({
  options: {
    type: Array,
    default: () => []
  },
  modelValue: {
    type: [Number, String, null],
    default: null
  },
  disabled: { type: Boolean, default: false }
})

const emit = defineEmits(['update:modelValue'])

function select(option) {
  emit('update:modelValue', option.id)
}
</script>

<template>
  <div class="exercise-grid">
    <button
      v-for="option in options"
      :key="option.id"
      type="button"
      class="ex-card"
      :class="{ selected: modelValue === option.id }"
      :disabled="disabled"
      @click="select(option)"
    >
      <span v-if="modelValue === option.id" class="ex-check">✓</span>
      <span class="ex-name">{{ exerciseEmoji(option.name) || '🏃' }} {{ option.name }}</span>
      <span class="ex-meta">{{ option.duration }}</span>
      <span class="ex-kcal">消耗 {{ option.calories_burn }} kcal</span>
    </button>
  </div>
</template>

<style scoped>
.exercise-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.ex-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 13px 12px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--surface);
  text-align: left;
  cursor: pointer;
  font-family: inherit;
  color: inherit;
  transition: border-color .18s ease, background .18s ease;
}

.ex-card:hover:not(:disabled) {
  border-color: var(--primary);
}

.ex-card.selected {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.ex-card:disabled {
  cursor: default;
  opacity: .72;
}

.ex-name {
  font-size: 13.5px;
  font-weight: 600;
}

.ex-meta {
  font-size: 11.5px;
  color: var(--muted);
}

.ex-kcal {
  margin-top: 7px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--primary-ink);
}

.ex-check {
  position: absolute;
  top: 9px;
  right: 9px;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  display: grid;
  place-items: center;
  font-size: 9px;
  line-height: 1;
}

@media (max-width: 640px) {
  .exercise-grid {
    grid-template-columns: 1fr;
  }
}
</style>
