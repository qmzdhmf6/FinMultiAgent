<template>
  <div id="app" class="dark-terminal">
    <header class="app-header">
      <div class="header-left" @click="$router.push('/')">
        <span class="logo-icon">◈</span>
        <div class="title-group">
          <span class="title">FinMultiAgent</span>
          <span class="subtitle">Multi-Analyst Research System</span>
        </div>
      </div>
      <nav class="header-nav">
        <router-link to="/" class="nav-link">Research</router-link>
        <router-link to="/history" class="nav-link">History</router-link>
        <button class="nav-link settings-btn" @click="showSettings = true" title="API Settings">⚙</button>
        <span class="status-dot" :class="serverOnline ? 'online' : 'offline'"></span>
        <span class="version">v1.0</span>
      </nav>
    </header>

    <main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>

    <div class="bg-grid"></div>

    <!-- Settings Modal -->
    <div v-if="showSettings" class="modal-overlay" @click.self="showSettings = false">
      <div class="modal">
        <div class="modal-header">
          <span>API SETTINGS</span>
          <button @click="showSettings = false" class="modal-close">×</button>
        </div>
        <div class="modal-body">
          <div class="field">
            <label>PROVIDER</label>
            <select v-model="provider" @change="onProviderChange">
              <option v-for="(p, k) in providers" :key="k" :value="k">{{ p.name }} — {{ p.desc }}</option>
            </select>
          </div>
          <div class="field">
            <label>API KEY</label>
            <input v-model="apiKey" type="password" :placeholder="'sk-...'" />
            <span class="hint" v-if="provider === 'deepseek'">Get key: <a href="https://platform.deepseek.com" target="_blank">platform.deepseek.com</a></span>
            <span class="hint" v-if="provider === 'openai'">Get key: <a href="https://platform.openai.com" target="_blank">platform.openai.com</a></span>
            <span class="hint" v-if="provider === 'bailian'">Get key: <a href="https://bailian.console.aliyun.com" target="_blank">bailian.console.aliyun.com</a></span>
            <span class="hint" v-if="provider === 'custom'">Enter any OpenAI-compatible endpoint</span>
          </div>
          <div class="field" v-if="provider === 'custom'">
            <label>BASE URL</label>
            <input v-model="baseUrl" placeholder="https://api.example.com/v1" />
          </div>
          <div class="field" v-if="provider === 'custom'">
            <label>MODEL NAME</label>
            <input v-model="modelName" placeholder="model-name" />
          </div>
          <div class="field">
            <label>STATUS</label>
            <div class="mode-badge" :class="mode">{{ mode }}</div>
            <span class="hint" style="margin-left:8px">{{ currentProvider }} / {{ currentModel }}</span>
          </div>
          <button class="save-btn" @click="saveSettings" :disabled="saving">
            {{ saving ? 'Saving...' : 'Apply' }}
          </button>
          <div v-if="msg" class="msg" :class="msgType">{{ msg }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const serverOnline = ref(false)
const showSettings = ref(false)
const apiKey = ref('')
const provider = ref('deepseek')
const baseUrl = ref('')
const modelName = ref('')
const saving = ref(false)
const mode = ref('cloud')
const currentProvider = ref('')
const currentModel = ref('')
const providers = ref<Record<string, any>>({})
const msg = ref('')
const msgType = ref('ok')

onMounted(async () => {
  try {
    const r = await fetch('/api/v1/research/history?limit=1')
    serverOnline.value = r.ok
  } catch { serverOnline.value = false }
  try {
    const r = await fetch('/api/v1/settings')
    const d = await r.json()
    mode.value = d.mode
    currentProvider.value = d.current_provider
    currentModel.value = d.current_model
    providers.value = d.providers
    provider.value = d.current_provider
  } catch {}
})

function onProviderChange() {
  const p = providers.value[provider.value]
  if (p && provider.value !== 'custom') {
    baseUrl.value = p.url
    modelName.value = p.model
  }
}

async function saveSettings() {
  saving.value = true; msg.value = ''
  try {
    const r = await fetch('/api/v1/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        provider: provider.value,
        api_key: apiKey.value,
        base_url: baseUrl.value,
        model: modelName.value,
      }),
    })
    const d = await r.json()
    mode.value = d.mode
    currentProvider.value = d.provider
    currentModel.value = d.model
    msg.value = `Switched to ${d.provider} (${d.mode} mode)`
    msgType.value = 'ok'
    if (!apiKey.value) msg.value = 'Key cleared. Using local mode.'
  } catch (e) {
    msg.value = 'Save failed'
    msgType.value = 'err'
  } finally { saving.value = false }
}
</script>

<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@300;400;500;600;700&display=swap');

:root {
  --bg-primary: #090d14;
  --bg-secondary: #111827;
  --bg-card: #151d2e;
  --bg-card-hover: #1a2540;
  --border: #1e2d45;
  --border-light: #263550;
  --text-primary: #e8ecf1;
  --text-secondary: #8899b4;
  --text-muted: #556880;
  --accent-green: #00e676;
  --accent-red: #ff3d5a;
  --accent-amber: #ffab00;
  --accent-blue: #448aff;
  --accent-cyan: #00e5ff;
  --accent-purple: #b388ff;
  --glow-green: 0 0 12px rgba(0,230,118,0.3);
  --glow-blue: 0 0 12px rgba(68,138,255,0.3);
  --radius: 10px;
  --radius-sm: 6px;
  --font-mono: 'JetBrains Mono', 'Cascadia Code', monospace;
  --font-sans: 'Inter', -apple-system, sans-serif;
}

* { margin: 0; padding: 0; box-sizing: border-box; }

body {
  font-family: var(--font-sans);
  background: var(--bg-primary);
  color: var(--text-primary);
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}

.dark-terminal {
  min-height: 100vh;
  position: relative;
}

.bg-grid {
  position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background-image:
    linear-gradient(rgba(30,45,85,0.08) 1px, transparent 1px),
    linear-gradient(90deg, rgba(30,45,85,0.08) 1px, transparent 1px);
  background-size: 60px 60px;
}

/* ─── Header ─────────────────────── */
.app-header {
  position: sticky; top: 0; z-index: 100;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 28px; height: 56px;
  background: rgba(17,24,39,0.85); backdrop-filter: blur(16px);
  border-bottom: 1px solid var(--border);
}
.header-left {
  display: flex; align-items: center; gap: 12px; cursor: pointer;
}
.logo-icon {
  font-size: 26px; color: var(--accent-green);
  filter: drop-shadow(0 0 8px rgba(0,230,118,0.4));
}
.title-group { display: flex; flex-direction: column; }
.title {
  font-family: var(--font-mono); font-size: 16px; font-weight: 700;
  letter-spacing: 2px; color: var(--text-primary);
  background: linear-gradient(135deg, var(--accent-green), var(--accent-cyan));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.subtitle { font-size: 10px; color: var(--text-muted); letter-spacing: 1px; }
.header-nav { display: flex; align-items: center; gap: 20px; }
.nav-link {
  font-size: 13px; font-weight: 500; color: var(--text-secondary);
  text-decoration: none; padding: 6px 12px; border-radius: 4px;
  transition: all 0.2s;
}
.nav-link:hover, .nav-link.router-link-active { color: var(--accent-green); background: rgba(0,230,118,0.08); }
.status-dot { width: 8px; height: 8px; border-radius: 50%; }
.status-dot.online { background: var(--accent-green); box-shadow: 0 0 8px rgba(0,230,118,0.6); }
.status-dot.offline { background: var(--accent-red); }
.version { font-family: var(--font-mono); font-size: 11px; color: var(--text-muted); }
.settings-btn { background: none; border: none; cursor: pointer; font-size: 16px; }

/* ─── Modal ──────────────────── */
.modal-overlay {
  position: fixed; inset: 0; z-index: 999;
  background: rgba(0,0,0,0.6); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
}
.modal {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius); width: 440px; max-width: 90vw;
  box-shadow: 0 20px 60px rgba(0,0,0,0.5);
}
.modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--border);
  font-family: var(--font-mono); font-size: 11px; letter-spacing: 2px; color: var(--text-muted);
}
.modal-close { background: none; border: none; color: var(--text-muted); font-size: 20px; cursor: pointer; }
.modal-close:hover { color: var(--accent-red); }
.modal-body { padding: 20px; }
.field { margin-bottom: 16px; }
.field label {
  display: block; font-family: var(--font-mono); font-size: 10px; letter-spacing: 2px;
  color: var(--text-muted); margin-bottom: 6px;
}
.field input {
  width: 100%; background: var(--bg-secondary); border: 1px solid var(--border);
  border-radius: var(--radius-sm); padding: 10px 14px; color: var(--text-primary);
  font-family: var(--font-mono); font-size: 13px; outline: none;
}
.field input:focus { border-color: var(--accent-green); }
.hint { display: block; font-size: 11px; color: var(--text-muted); margin-top: 4px; }
.hint a { color: var(--accent-green); }
.mode-badge {
  display: inline-block; font-family: var(--font-mono); font-size: 11px; letter-spacing: 1px;
  padding: 4px 12px; border-radius: 4px;
}
.mode-badge.cloud { color: var(--accent-green); background: rgba(0,230,118,0.1); }
.mode-badge.local { color: var(--accent-amber); background: rgba(255,171,0,0.1); }
.save-btn {
  width: 100%; background: linear-gradient(135deg, #00c853, #00e676); color: #000;
  border: none; border-radius: var(--radius-sm); padding: 10px;
  font-family: var(--font-mono); font-size: 13px; font-weight: 600; cursor: pointer;
}
.save-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.msg { margin-top: 10px; font-size: 12px; padding: 6px 10px; border-radius: 4px; }
.msg.ok { color: var(--accent-green); background: rgba(0,230,118,0.08); }
.msg.err { color: var(--accent-red); background: rgba(255,61,90,0.08); }

/* ─── Main ─────────────────────── */
.app-main {
  position: relative; z-index: 1;
  max-width: 1440px; margin: 0 auto; padding: 24px;
}

/* ─── Transitions ──────────────── */
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* ─── Scrollbar ────────────────── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--border-light); }
</style>
