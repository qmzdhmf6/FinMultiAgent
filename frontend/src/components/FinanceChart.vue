<template>
  <div class="finance-chart">
    <div ref="chartRef" :style="{ width: '100%', height: height + 'px' }" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps<{
  data?: {
    dates: string[]
    kline: number[][]   // [[open, close, low, high], ...]
    volumes: number[]
    ma5?: number | null
    ma10?: number | null
    ma20?: number | null
  }
  height?: number
  title?: string
}>()

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

function buildOption() {
  const d = props.data
  if (!d || !d.dates?.length) return null

  const dates = d.dates
  const kline = d.kline
  const volumes = d.volumes

  // Calculate MAs from kline data if not provided
  const closes = kline.map(k => k[1])
  const calcMA = (period: number) => {
    if (closes.length < period) return []
    const result: (number | null)[] = new Array(period - 1).fill(null)
    for (let i = period - 1; i < closes.length; i++) {
      let sum = 0
      for (let j = i - period + 1; j <= i; j++) sum += closes[j]
      result.push(+(sum / period).toFixed(2))
    }
    return result
  }
  const ma5 = calcMA(5)
  const ma10 = calcMA(10)
  const ma20 = calcMA(20)

  const textColor = '#8899b4'
  const borderColor = '#1e2d45'
  return {
    title: { text: props.title || '', left: 'center', textStyle: { fontSize: 12, color: '#e8ecf1' } },
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: {
      data: ['K线', 'MA5', 'MA10', 'MA20', '成交量'], bottom: 0,
      textStyle: { fontSize: 10, color: textColor },
    },
    grid: [
      { left: '10%', right: '5%', top: 40, height: '48%' },
      { left: '10%', right: '5%', top: '62%', height: '15%' },
    ],
    xAxis: [
      {
        type: 'category', data: dates, gridIndex: 0,
        axisLabel: { show: false },
        axisLine: { show: false },
        axisTick: { show: false },
      },
      {
        type: 'category', data: dates, gridIndex: 1,
        axisLabel: { fontSize: 9, color: textColor, interval: Math.floor(dates.length / 5) },
        axisLine: { lineStyle: { color: borderColor } },
        axisTick: { show: false },
      },
    ],
    yAxis: [
      {
        type: 'value', gridIndex: 0, scale: true,
        axisLabel: { fontSize: 9, color: textColor },
        splitLine: { lineStyle: { color: borderColor, type: 'dashed' } },
        splitNumber: 4, position: 'right',
      },
      {
        type: 'value', gridIndex: 1,
        axisLabel: { fontSize: 9, color: textColor, show: false },
        splitLine: { show: false },
        splitNumber: 3, position: 'right',
      },
    ],
    series: [
      {
        name: 'K线', type: 'candlestick', xAxisIndex: 0, yAxisIndex: 0,
        data: kline,
        itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' },
      },
      { name: 'MA5', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma5, smooth: true, lineStyle: { width: 1 }, symbol: 'none' },
      { name: 'MA10', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma10, smooth: true, lineStyle: { width: 1 }, symbol: 'none' },
      { name: 'MA20', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma20, smooth: true, lineStyle: { width: 1 }, symbol: 'none' },
      {
        name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volumes,
        itemStyle: { color: (params: any) => kline[params.dataIndex]?.[1] >= kline[params.dataIndex]?.[0] ? '#ef5350' : '#26a69a' },
      },
    ],
  }
}

function render() {
  if (!chartRef.value) return
  if (!chart) chart = echarts.init(chartRef.value)
  const opt = buildOption()
  if (opt) chart.setOption(opt, true)
}

onMounted(() => nextTick(render))
watch(() => props.data, () => nextTick(render), { deep: true })
</script>

<style scoped>
.finance-chart { width: 100%; }
</style>
