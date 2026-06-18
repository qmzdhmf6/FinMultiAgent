import { ref } from 'vue'
import { useRouter } from 'vue-router'
import type { ResearchRequest, ResearchTask } from '@/types'

export function useResearch() {
  const router = useRouter()
  const loading = ref(false)
  const error = ref('')

  async function startResearch(params: ResearchRequest) {
    loading.value = true
    error.value = ''

    try {
      const response = await fetch('/api/v1/research', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      })

      if (!response.ok) {
        throw new Error(`请求失败: ${response.status}`)
      }

      const task: ResearchTask = await response.json()
      // 跳转到研究页面，后续通过WebSocket连接
      router.push({
        name: 'research',
        params: { taskId: task.task_id },
        query: {
          symbol: params.stock_symbol,
          name: params.stock_name,
          market: params.market,
          debate: params.enable_debate ? '1' : '0',
        },
      })
    } catch (e: any) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  async function getReport(taskId: string): Promise<string | null> {
    try {
      const response = await fetch(`/api/v1/research/${taskId}/report`)
      if (!response.ok) return null
      const data = await response.json()
      return data.report
    } catch {
      return null
    }
  }

  return {
    loading,
    error,
    startResearch,
    getReport,
  }
}
