<template>
  <div class="research-page">
    <!-- Status bar -->
    <div class="status-bar">
      <div class="sb-left">
        <div class="phase-indicator" :class="store.status">
          <span class="phase-dot"></span>
          <span>{{ store.phaseLabel }}</span>
        </div>
        <span class="sb-symbol">{{ store.stockSymbol || '...' }}</span>
      </div>
      <div class="sb-center">
        <div class="progress-track">
          <div class="progress-fill" :style="{ width: (store.progress * 100) + '%' }"></div>
        </div>
      </div>
      <div class="sb-right">
        <span class="sb-time">{{ elapsed }}s</span>
      </div>
    </div>

    <!-- 3-column grid -->
    <div class="content-grid">
      <!-- Left: Analyst cards -->
      <div class="panel panel-left">
        <div class="panel-header">ANALYSTS</div>
        <AgentCard v-for="r in store.agentResults" :key="r.agent_name" :result="r" />
        <div v-if="!store.agentResults.length" class="panel-empty">
          <div v-if="store.isRunning" class="pulse-text">Awaiting analysis...</div>
          <div v-else class="idle-text">No data</div>
        </div>
      </div>

      <!-- Center: Chart + Debate -->
      <div class="panel panel-center">
        <div class="panel-header">CHART & DEBATE</div>
        <div v-if="chartReady" class="chart-container">
          <FinanceChart :data="chartData" :height="220" :title="store.stockSymbol" />
        </div>
        <DebateStream :entries="store.debateHistory" :running="store.isRunning" />
        <div class="event-feed">
          <div v-for="(evt, i) in store.events.slice(-15)" :key="i" class="evt-line" :class="evt.type">
            <span class="evt-time">{{ String(store.events.length - i).padStart(2, '0') }}</span>
            <span class="evt-msg">{{ evt.message }}</span>
          </div>
        </div>
      </div>

      <!-- Right: Report -->
      <div class="panel panel-right">
        <div class="panel-header">RESEARCH REPORT</div>
        <ReportView :content="store.report" :loading="store.isRunning" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useResearchStore } from '@/stores/research'
import { useWebSocket } from '@/composables/useWebSocket'
import AgentCard from '@/components/AgentCard.vue'
import DebateStream from '@/components/DebateStream.vue'
import ReportView from '@/components/ReportView.vue'
import FinanceChart from '@/components/FinanceChart.vue'

const route = useRoute()
const store = useResearchStore()
const { connect } = useWebSocket()
const chartReady = ref(false)
const chartData = ref<any>(null)
const elapsed = ref(0)
let timer: any = null

const statusType = computed(() => {
  const m: Record<string, string> = {
    collecting: 'info', analyzing: 'warning', debating: 'warning',
    synthesizing: '', done: 'success', error: 'danger',
  }
  return m[store.status] || 'info'
})

onMounted(() => {
  store.reset()
  const taskId = route.params.taskId as string
  const symbol = route.query.symbol as string
  const name = route.query.name as string || ''
  const market = route.query.market as string || 'a'
  const debate = route.query.debate !== '0'

  store.taskId = taskId
  store.stockSymbol = symbol

  if (taskId && symbol) {
    connect(taskId, { stock_symbol: symbol, stock_name: name, market, enable_debate: debate })
    fetchReportIfDone(taskId)
  }
  fetchChartData(symbol)

  timer = setInterval(() => { elapsed.value++ }, 1000)
})

// 任务完成/出错时停止计时
watch(() => store.status, (s) => {
  if (s === 'done' || s === 'error') {
    if (timer) { clearInterval(timer); timer = null }
  }
})

onUnmounted(() => { if (timer) clearInterval(timer) })

async function fetchReportIfDone(taskId: string) {
  try {
    const r = await fetch(`/api/v1/research/${taskId}`)
    const d = await r.json()
    if (d.status === 'done' && d.report) {
      store.status = 'done'; store.progress = 1; store.report = d.report
    }
  } catch { /* */ }
}

async function fetchChartData(symbol: string) {
  try {
    const r = await fetch(`/api/v1/research/chart/${symbol}`)
    const d = await r.json()
    if (!d.error && d.dates?.length) { chartData.value = d; chartReady.value = true }
  } catch { /* */ }
}
</script>

<style scoped>
.research-page { max-width: 100%; }

/* ─── Status Bar ─────────────── */
.status-bar {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 20px; background: var(--bg-card);
  border: 1px solid var(--border); border-radius: var(--radius);
  margin-bottom: 16px;
}
.sb-left { display: flex; align-items: center; gap: 14px; }
.phase-indicator {
  display: flex; align-items: center; gap: 8px;
  font-family: var(--font-mono); font-size: 12px; letter-spacing: 1px;
  padding: 4px 12px; border-radius: 4px; background: rgba(255,255,255,0.03);
}
.phase-dot {
  width: 8px; height: 8px; border-radius: 50%; background: var(--accent-blue);
  animation: pulse-dot 1.5s ease infinite;
}
.phase-indicator.done .phase-dot { background: var(--accent-green); animation: none; }
.phase-indicator.error .phase-dot { background: var(--accent-red); animation: none; }
@keyframes pulse-dot { 0%,100%{opacity:1} 50%{opacity:0.3} }
.sb-symbol { font-family: var(--font-mono); font-size: 16px; font-weight: 600; }

.sb-center { flex: 1; margin: 0 32px; }
.progress-track {
  height: 4px; background: var(--border); border-radius: 2px; overflow: hidden;
}
.progress-fill {
  height: 100%; background: linear-gradient(90deg, var(--accent-green), var(--accent-cyan));
  border-radius: 2px; transition: width 0.5s ease;
}

.sb-right { font-family: var(--font-mono); font-size: 12px; color: var(--text-muted); }

/* ─── 3-col Grid ─────────────── */
.content-grid {
  display: grid; grid-template-columns: 300px 1fr 1fr; gap: 14px; min-height: 70vh;
}
@media (max-width: 1200px) { .content-grid { grid-template-columns: 1fr; } }

.panel {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius); overflow-y: auto;
  max-height: calc(100vh - 150px);
}
.panel-header {
  font-family: var(--font-mono); font-size: 10px; letter-spacing: 3px;
  color: var(--text-muted); padding: 14px 16px 10px;
  border-bottom: 1px solid var(--border); position: sticky; top: 0;
  background: var(--bg-card); z-index: 2;
}
.panel-empty { padding: 24px 16px; text-align: center; }
.pulse-text { color: var(--accent-blue); font-size: 13px; animation: pulse-text 2s ease infinite; }
@keyframes pulse-text { 0%,100%{opacity:1} 50%{opacity:0.4} }
.idle-text { color: var(--text-muted); font-size: 13px; }

.chart-container { padding: 10px 12px; background: #0a0f18; border-bottom: 1px solid var(--border); }

/* ─── Event Feed ─────────────── */
.event-feed { padding: 8px 16px 12px; max-height: 200px; overflow-y: auto; }
.evt-line { display: flex; gap: 10px; padding: 3px 0; font-size: 11px; }
.evt-time { font-family: var(--font-mono); color: var(--text-muted); min-width: 20px; }
.evt-msg { color: var(--text-secondary); }
.evt-line.agent_done .evt-msg { color: var(--accent-green); }
.evt-line.error .evt-msg { color: var(--accent-red); }
</style>
