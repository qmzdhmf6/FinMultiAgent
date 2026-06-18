<template>
  <div class="agent-card" :class="{ active: result.content }" :style="{ '--accent': color }">
    <div class="ac-header">
      <span class="ac-icon">{{ icon }}</span>
      <div class="ac-meta">
        <span class="ac-name">{{ result.agent_role }}</span>
        <span class="ac-status" v-if="result.content">● analyzed</span>
        <span class="ac-status dim" v-else>○ pending</span>
      </div>
    </div>
    <div v-if="result.content" class="ac-body">
      <div class="ac-points">
        <div v-for="(p, i) in result.key_points.slice(0, 4)" :key="i" class="ac-point">{{ p }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { AgentResult } from '@/types'
import { AGENT_COLORS, AGENT_ICONS } from '@/types'

const props = defineProps<{ result: AgentResult }>()
const color = computed(() => AGENT_COLORS[props.result.agent_name] || '#909399')
const icon = computed(() => AGENT_ICONS[props.result.agent_name] || '?')
</script>

<style scoped>
.agent-card {
  padding: 12px 16px; border-left: 2px solid transparent;
  border-bottom: 1px solid var(--border); transition: all 0.3s;
}
.agent-card.active { border-left-color: var(--accent); background: rgba(255,255,255,0.01); }
.ac-header { display: flex; align-items: center; gap: 10px; }
.ac-icon { font-size: 18px; }
.ac-meta { display: flex; flex-direction: column; }
.ac-name { font-size: 13px; font-weight: 600; }
.ac-status { font-size: 10px; font-family: var(--font-mono); }
.ac-status { color: var(--accent-green); }
.ac-status.dim { color: var(--text-muted); }
.ac-body { margin-top: 8px; }
.ac-points { display: flex; flex-direction: column; gap: 4px; }
.ac-point {
  font-size: 11px; color: var(--text-secondary); line-height: 1.5;
  padding-left: 12px; position: relative;
}
.ac-point::before {
  content: '▹'; position: absolute; left: 0; color: var(--accent);
}
</style>
