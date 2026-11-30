<script setup>
import { computed } from 'vue'
import { unitMeta } from '../utils/portionUnits'

const props = defineProps({
  unit: { type: String, default: '' },
  size: { type: String, default: 'sm' }
})

const meta = computed(() => unitMeta(props.unit))
</script>

<template>
  <span v-if="meta" class="unit-badge" :class="size" :title="meta.name">
    {{ meta.char }}
  </span>
</template>

<style scoped>
.unit-badge {
  display: inline-grid;
  place-items: center;
  width: 17px;
  height: 17px;
  flex: none;
  border-radius: 5px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 9.5px;
  font-weight: 700;
  line-height: 1;
  vertical-align: 1px;
}

.unit-badge.md {
  width: 21px;
  height: 21px;
  border-radius: 6px;
  font-size: 10.5px;
}
</style>
