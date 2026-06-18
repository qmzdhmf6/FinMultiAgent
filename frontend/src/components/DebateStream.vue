<template>
  <div class="debate-stream">
    <div v-if="!entries.length && !running" class="ds-empty">No debate rounds</div>
    <div v-if="running && !entries.length" class="ds-waiting">Waiting for debate...</div>
    <TransitionGroup name="ds-item" tag="div">
      <div v-for="(e, i) in entries" :key="i" class="ds-entry">
        <div class="ds-round">R{{ i + 1 }}</div>
        <div class="ds-body">
          <div class="ds-criticism">
            <span class="ds-actor" :style="{color: agentColor(e.critic_agent)}">{{ e.critic_role }}</span>
            <span class="ds-arrow">→</span>
            <span class="ds-actor" :style="{color: agentColor(e.target_agent)}">{{ e.target_role }}</span>
            <p>{{ truncate(e.criticism, 180) }}</p>
          </div>
          <div v-if="e.response" class="ds-response">
            <p>{{ truncate(e.response, 150) }}</p>
          </div>
        </div>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup lang="ts">
import type { DebateEntry } from '@/types'
import { AGENT_COLORS } from '@/types'

defineProps<{ entries: DebateEntry[]; running: boolean }>()

function agentColor(name: string) { return AGENT_COLORS[name] || '#909399' }
function truncate(s: string, n: number) { return s.length > n ? s.slice(0, n) + '...' : s }
</script>

<style scoped>
.debate-stream { padding: 8px 16px; }
.ds-empty, .ds-waiting { text-align: center; padding: 16px; font-size: 12px; color: var(--text-muted); }
.ds-entry { display: flex; gap: 10px; margin-bottom: 10px; }
.ds-round {
  font-family: var(--font-mono); font-size: 10px; color: var(--accent-blue);
  background: rgba(68,138,255,0.1); border: 1px solid rgba(68,138,255,0.2);
  border-radius: 3px; padding: 2px 6px; height: fit-content; margin-top: 2px;
}
.ds-body { flex: 1; }
.ds-actor { font-size: 11px; font-weight: 600; }
.ds-arrow { color: var(--text-muted); margin: 0 4px; font-size: 10px; }
.ds-criticism { margin-bottom: 4px; }
.ds-criticism p, .ds-response p {
  font-size: 11px; color: var(--text-secondary); line-height: 1.5; margin-top: 3px;
}
.ds-response p {
  padding: 4px 8px; background: rgba(68,138,255,0.05);
  border-left: 2px solid rgba(68,138,255,0.3); border-radius: 0 4px 4px 0;
}
.ds-item-enter-active { transition: all 0.3s ease; }
.ds-item-enter-from { opacity: 0; transform: translateX(-12px); }
</style>
