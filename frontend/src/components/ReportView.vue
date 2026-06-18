<template>
  <div class="report-view">
    <div v-if="loading" class="report-loading">
      <div class="loading-bar"></div>
      <span>Generating report...</span>
    </div>
    <div v-else-if="content" class="report-content" v-html="rendered" />
    <div v-else class="report-waiting">Report will appear here after synthesis</div>
    <div v-if="content" class="report-actions">
      <button @click="copyReport">Copy</button>
      <button @click="downloadReport">Download .md</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

const props = defineProps<{ content: string; loading: boolean }>()

const md = new MarkdownIt({ breaks: true,
  highlight(s: string, lang: string) {
    if (lang && hljs.getLanguage(lang)) {
      try { return hljs.highlight(s, { language: lang }).value } catch { /* */ }
    }
    return ''
  }
})

const rendered = computed(() => props.content ? md.render(props.content) : '')

function copyReport() {
  navigator.clipboard.writeText(props.content)
}
function downloadReport() {
  const b = new Blob([props.content], { type: 'text/markdown' })
  const a = document.createElement('a'); a.href = URL.createObjectURL(b)
  a.download = `report_${Date.now()}.md`; a.click()
}
</script>

<style scoped>
.report-view { padding: 16px; min-height: 120px; }
.report-loading { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 32px; }
.loading-bar {
  width: 120px; height: 3px; background: var(--border); border-radius: 2px; overflow: hidden;
}
.loading-bar::after {
  content: ''; display: block; width: 40%; height: 100%;
  background: var(--accent-green);
  animation: slide-bar 1.2s ease infinite;
}
@keyframes slide-bar { 0%{transform:translateX(-100%)} 100%{transform:translateX(350%)} }
.report-loading span { font-size: 12px; color: var(--text-muted); }
.report-waiting { text-align: center; padding: 32px 16px; color: var(--text-muted); font-size: 13px; }

.report-content {
  font-size: 13px; line-height: 1.75; color: var(--text-secondary);
}
.report-content :deep(h1) { font-size: 17px; color: var(--text-primary); margin: 12px 0 8px; }
.report-content :deep(h2) { font-size: 14px; color: var(--text-primary); margin: 10px 0 6px; }
.report-content :deep(h3) { font-size: 13px; color: var(--text-secondary); margin: 8px 0 4px; }
.report-content :deep(table) {
  width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 11px;
}
.report-content :deep(th), .report-content :deep(td) {
  border: 1px solid var(--border); padding: 5px 8px; text-align: left;
}
.report-content :deep(th) { background: rgba(255,255,255,0.03); font-weight: 600; }
.report-content :deep(blockquote) {
  border-left: 2px solid var(--accent-green); padding: 6px 10px; margin: 6px 0;
  background: rgba(0,230,118,0.05); color: var(--text-secondary);
}
.report-content :deep(code) {
  background: rgba(255,255,255,0.05); padding: 2px 5px; border-radius: 3px;
  font-family: var(--font-mono); font-size: 11px;
}
.report-content :deep(hr) { border: none; border-top: 1px solid var(--border); margin: 12px 0; }

.report-actions {
  display: flex; gap: 8px; margin-top: 16px; padding-top: 12px;
  border-top: 1px solid var(--border);
}
.report-actions button {
  background: var(--bg-secondary); border: 1px solid var(--border);
  color: var(--text-secondary); font-family: var(--font-mono); font-size: 11px;
  padding: 5px 12px; border-radius: 4px; cursor: pointer; transition: all 0.2s;
}
.report-actions button:hover { border-color: var(--accent-green); color: var(--accent-green); }
</style>
