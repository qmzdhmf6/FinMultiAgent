/** 前端类型定义 */

export interface ResearchRequest {
  stock_symbol: string
  stock_name: string
  market: 'a' | 'us'
  enable_debate: boolean
}

export interface ResearchTask {
  task_id: string
  status: 'queued' | 'collecting' | 'analyzing' | 'debating' | 'synthesizing' | 'done' | 'error'
  stock_symbol: string
  progress: number
  report: string | null
  events: WsEvent[]
  error_message?: string
}

export interface WsEvent {
  type: 'phase' | 'agent_start' | 'agent_done' | 'debate_round' | 'debate_critic'
    | 'debate_criticism' | 'debate_response' | 'report' | 'final_report' | 'done' | 'error'
  phase?: string
  agent?: string
  role?: string
  critic?: string
  critic_role?: string
  target?: string
  target_role?: string
  round?: number
  message?: string
  content?: string
  key_points?: string[]
}

export interface AgentResult {
  agent_name: string
  agent_role: string
  content: string
  key_points: string[]
  confidence: number
}

export interface DebateEntry {
  round: number
  critic_agent: string
  critic_role: string
  target_agent: string
  target_role: string
  criticism: string
  response: string
}

export interface StockInfo {
  symbol: string
  name: string
  market: string
}

export const AGENT_COLORS: Record<string, string> = {
  value_investor: '#409EFF',
  growth_hunter: '#67C23A',
  technical_analyst: '#E6A23C',
  macro_economist: '#F56C6C',
  editor: '#909399',
}

export const AGENT_ICONS: Record<string, string> = {
  value_investor: '💎',
  growth_hunter: '🚀',
  technical_analyst: '📊',
  macro_economist: '🌍',
  editor: '📝',
}
