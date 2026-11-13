<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { GaugeChart } from 'echarts/charts'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([GaugeChart, CanvasRenderer])

const props = defineProps({
  consumed: { type: Number, default: 0 },
  target: { type: Number, default: 1400 }
})

const chartEl = ref(null)
let chart = null
let observer = null

function render() {
  if (!chart) return
  chart.setOption({
    series: [
      {
        type: 'gauge',
        startAngle: 90,
        endAngle: -270,
        radius: '92%',
        center: ['50%', '50%'],
        min: 0,
        max: props.target || 1400,
        pointer: { show: false },
        progress: {
          show: true,
          overlap: false,
          roundCap: true,
          clip: false,
          itemStyle: { color: '#0f9d6e' }
        },
        axisLine: {
          lineStyle: { width: 14, color: [[1, '#e7f1ec']] }
        },
        splitLine: { show: false },
        axisTick: { show: false },
        axisLabel: { show: false },
        anchor: { show: false },
        title: { show: false },
        detail: { show: false },
        data: [{ value: Math.min(props.consumed, props.target || 1400) }]
      }
    ]
  })
}

onMounted(() => {
  chart = echarts.init(chartEl.value)
  render()
  observer = new ResizeObserver(() => chart && chart.resize())
  observer.observe(chartEl.value)
})

watch(
  () => [props.consumed, props.target],
  render,
  { deep: true }
)

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template>
  <div class="ring-wrap">
    <div ref="chartEl" class="ring-chart"></div>
    <div class="ring-center">
      <div class="ring-num">{{ consumed.toLocaleString() }}</div>
      <div class="ring-label">/ {{ target.toLocaleString() }} kcal</div>
    </div>
  </div>
</template>

<style scoped>
.ring-wrap {
  position: relative;
  width: 188px;
  height: 188px;
  margin: 0 auto;
}

.ring-chart {
  width: 100%;
  height: 100%;
}

.ring-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.ring-num {
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}

.ring-label {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--muted);
}
</style>
