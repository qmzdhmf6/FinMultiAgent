<template>
  <div class="history-page">
    <div class="section-label">RESEARCH HISTORY</div>

    <div v-if="!tasks.length && !loading" class="empty-state">
      <span class="empty-icon">📋</span>
      <p>No research tasks yet.</p>
      <router-link to="/" class="cta-link">Start your first research →</router-link>
    </div>

    <div v-else class="task-list">
      <div v-for="t in tasks" :key="t.task_id" class="task-row" @click="viewReport(t.task_id)">
        <div class="task-main">
          <span class="task-symbol">{{ t.stock_symbol }}</span>
          <span class="task-name">{{ t.stock_name || '—' }}</span>
        </div>
        <div class="task-status">
          <span class="tag" :class="t.status">{{ t.status }}</span>
        </div>
        <div class="task-preview">{{ t.report_preview || '—' }}</div>
        <button class="task-del" @click.stop="deleteTask(t.task_id)" title="Delete">×</button>
      </div>
    </div>

    <div class="refresh-row">
      <button @click="fetchHistory" :disabled="loading">{{ loading ? 'Loading...' : 'Refresh' }}</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

interface HTask { task_id:string; stock_symbol:string; stock_name:string; status:string; progress:number; report_preview:string }
const router = useRouter()
const tasks = ref<HTask[]>([])
const loading = ref(false)

async function fetchHistory() {
  loading.value = true
  try { tasks.value = await (await fetch('/api/v1/research/history')).json() }
  catch { /* */ }
  finally { loading.value = false }
}

function viewReport(id: string) { router.push({ name: 'research', params: { taskId: id } }) }
async function deleteTask(id: string) {
  await fetch(`/api/v1/research/history/${id}`, { method: 'DELETE' })
  tasks.value = tasks.value.filter(t => t.task_id !== id)
}

onMounted(fetchHistory)
</script>

<style scoped>
.history-page { max-width: 960px; margin: 0 auto; padding: 24px; }
.section-label {
  font-family: var(--font-mono); font-size: 10px; letter-spacing: 3px;
  color: var(--text-muted); margin-bottom: 20px;
}
.empty-state { text-align: center; padding: 64px 0; }
.empty-icon { font-size: 40px; display: block; margin-bottom: 12px; }
.empty-state p { color: var(--text-secondary); margin-bottom: 12px; }
.cta-link { color: var(--accent-green); text-decoration: none; font-weight: 500; }

.task-list { display: flex; flex-direction: column; gap: 6px; }
.task-row {
  display: flex; align-items: center; gap: 16px; padding: 12px 16px;
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius-sm); cursor: pointer; transition: all 0.2s;
}
.task-row:hover { border-color: var(--accent-green); background: var(--bg-card-hover); }
.task-main { display: flex; gap: 10px; align-items: baseline; min-width: 160px; }
.task-symbol { font-family: var(--font-mono); font-size: 14px; font-weight: 600; }
.task-name { font-size: 12px; color: var(--text-muted); }
.task-status { min-width: 90px; }
.tag {
  font-family: var(--font-mono); font-size: 10px; padding: 2px 8px;
  border-radius: 3px; letter-spacing: 1px;
}
.tag.done { color: var(--accent-green); background: rgba(0,230,118,0.1); }
.tag.error { color: var(--accent-red); background: rgba(255,61,90,0.1); }
.tag.analyzing, .tag.debating, .tag.synthesizing, .tag.collecting { color: var(--accent-amber); background: rgba(255,171,0,0.1); }
.task-preview { flex: 1; font-size: 11px; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.task-del {
  background: none; border: none; color: var(--text-muted); font-size: 18px;
  cursor: pointer; padding: 4px 8px; border-radius: 4px;
}
.task-del:hover { color: var(--accent-red); background: rgba(255,61,90,0.1); }
.refresh-row { margin-top: 16px; text-align: center; }
.refresh-row button {
  background: var(--bg-card); border: 1px solid var(--border);
  color: var(--text-secondary); font-family: var(--font-mono); font-size: 11px;
  padding: 6px 16px; border-radius: 4px; cursor: pointer;
}
.refresh-row button:hover { border-color: var(--accent-green); color: var(--accent-green); }
</style>
