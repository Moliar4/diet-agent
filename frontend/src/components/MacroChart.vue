<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([BarChart, GridComponent, CanvasRenderer])

const props = defineProps({
  macros: {
    type: Array,
    default: () => []
  }
})

const chartEl = ref(null)
let chart = null
let observer = null

const colors = ['#0f9d6e', '#5bbf9f', '#9fd9c5']

// 营养素标签前的 emoji；canvas 渲染需要显式指定 emoji 字体栈
const MACRO_EMOJI = { 蛋白质: '🍗', 碳水: '🍚', 脂肪: '🥑' }
const EMOJI_FONT = '"Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", "Microsoft YaHei", sans-serif'

function render() {
  if (!chart) return
  const labels = props.macros.map((m) => `${MACRO_EMOJI[m.label] || ''} ${m.label}`.trim())
  const targets = props.macros.map((m) => m.target)
  const values = props.macros.map((m) => m.value)
  const maxTarget = Math.max(...targets, 1)

  chart.setOption({
    grid: { left: 78, right: 76, top: 6, bottom: 6 },
    xAxis: {
      type: 'value',
      max: Math.round(maxTarget * 1.18),
      show: false
    },
    yAxis: {
      type: 'category',
      data: labels,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#43564c', fontSize: 12, fontFamily: EMOJI_FONT }
    },
    series: [
      {
        type: 'bar',
        barWidth: 8,
        silent: true,
        data: targets,
        itemStyle: { color: '#e7f1ec', borderRadius: 99 },
        // 数值标签挂在灰色目标轨道末端（整条轨道的右侧），避免压在轨道上
        label: {
          show: true,
          position: 'right',
          distance: 10,
          fontSize: 11,
          color: '#71847a',
          formatter: (params) => {
            const value = props.macros[params.dataIndex]?.value ?? 0
            const target = props.macros[params.dataIndex]?.target ?? 0
            return `${value} / ${target} g`
          }
        }
      },
      {
        type: 'bar',
        barWidth: 8,
        silent: true,
        barGap: '-100%',
        data: values.map((value, index) => ({
          value,
          itemStyle: { color: colors[index % colors.length], borderRadius: 99 }
        })),
        label: { show: false }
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

watch(() => props.macros, render, { deep: true })

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template>
  <div ref="chartEl" class="macro-chart"></div>
</template>

<style scoped>
.macro-chart {
  width: 100%;
  height: 168px;
}
</style>
