import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { WsEvent, DebateEntry, AgentResult } from '@/types'

export const useResearchStore = defineStore('research', () => {
  const taskId = ref('')
  const stockSymbol = ref('')
  const status = ref('idle')
  const progress = ref(0)
  const report = ref('')
  const events = ref<WsEvent[]>([])
  const errorMessage = ref('')

  // Agent分析结果
  const agentResults = ref<AgentResult[]>([])
  const debateHistory = ref<DebateEntry[]>([])

  const isRunning = computed(() =>
    ['collecting', 'analyzing', 'debating', 'synthesizing'].includes(status.value)
  )

  const phaseLabel = computed(() => {
    const map: Record<string, string> = {
      collecting: '数据采集',
      analyzing: '分析中',
      debating: '辩论中',
      synthesizing: '生成报告',
      done: '完成',
      error: '出错',
    }
    return map[status.value] || status.value
  })

  function addEvent(event: WsEvent) {
    events.value.push(event)

    switch (event.type) {
      case 'phase':
        if (event.phase === 'collect') status.value = 'collecting'
        if (event.phase === 'analyze') status.value = 'analyzing'
        if (event.phase === 'debate') status.value = 'debating'
        if (event.phase === 'synthesize') status.value = 'synthesizing'
        break

      case 'agent_done':
        if (event.agent && event.role && event.content) {
          const existing = agentResults.value.find(r => r.agent_name === event.agent)
          if (existing) {
            existing.content = event.content
            existing.key_points = event.key_points || []
          } else {
            agentResults.value.push({
              agent_name: event.agent,
              agent_role: event.role,
              content: event.content,
              key_points: event.key_points || [],
              confidence: 0.7,
            })
          }
        }
        break

      case 'debate_criticism':
        if (event.critic && event.target && event.content) {
          debateHistory.value.push({
            round: debateHistory.value.length + 1,
            critic_agent: event.critic,
            critic_role: event.critic_role || '',
            target_agent: event.target,
            target_role: event.target_role || '',
            criticism: event.content,
            response: '',
          })
        }
        break

      case 'debate_response':
        if (event.responder && event.content) {
          const last = debateHistory.value[debateHistory.value.length - 1]
          if (last && last.target_agent === event.responder) {
            last.response = event.content
          }
        }
        break

      case 'report':
      case 'final_report':
        if (event.content) {
          report.value = event.content
        }
        break

      case 'done':
        status.value = 'done'
        progress.value = 1
        break

      case 'error':
        status.value = 'error'
        errorMessage.value = event.message || ''
        break
    }
  }

  function reset() {
    taskId.value = ''
    stockSymbol.value = ''
    status.value = 'idle'
    progress.value = 0
    report.value = ''
    events.value = []
    errorMessage.value = ''
    agentResults.value = []
    debateHistory.value = []
  }

  return {
    taskId, stockSymbol, status, progress, report,
    events, errorMessage, agentResults, debateHistory,
    isRunning, phaseLabel, addEvent, reset,
  }
})
