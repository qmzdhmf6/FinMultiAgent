import { ref, onUnmounted } from 'vue'
import { useResearchStore } from '@/stores/research'
import type { WsEvent } from '@/types'

export function useWebSocket() {
  const ws = ref<WebSocket | null>(null)
  const connected = ref(false)
  const store = useResearchStore()

  function connect(taskId: string, params: {
    stock_symbol: string
    stock_name?: string
    market?: string
    enable_debate?: boolean
  }) {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = location.host
    const url = `${protocol}//${host}/ws/research/${taskId}`

    ws.value = new WebSocket(url)

    ws.value.onopen = () => {
      connected.value = true
      store.taskId = taskId
      store.stockSymbol = params.stock_symbol
      store.status = 'collecting'
      // 发送启动参数
      ws.value!.send(JSON.stringify(params))
    }

    ws.value.onmessage = (event) => {
      try {
        const data: WsEvent = JSON.parse(event.data)
        store.addEvent(data)
      } catch (e) {
        console.error('WebSocket消息解析失败:', e)
      }
    }

    ws.value.onerror = (error) => {
      console.error('WebSocket错误:', error)
    }

    ws.value.onclose = () => {
      connected.value = false
    }
  }

  function disconnect() {
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
    connected.value = false
  }

  onUnmounted(() => {
    disconnect()
  })

  return {
    ws,
    connected,
    connect,
    disconnect,
  }
}
