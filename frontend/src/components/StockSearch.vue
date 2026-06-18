<template>
  <div class="stock-search">
    <div class="search-card">
      <div class="search-row">
        <div class="input-group main-input">
          <label>STOCK SYMBOL</label>
          <input v-model="form.stock_symbol" placeholder="e.g. 600519" @keyup.enter="handleSubmit" />
        </div>
        <div class="input-group">
          <label>NAME (OPTIONAL)</label>
          <input v-model="form.stock_name" placeholder="Kweichow Moutai" />
        </div>
        <div class="input-group market-select">
          <label>MARKET</label>
          <select v-model="form.market">
            <option value="a">A-Share</option>
            <option value="us">US Market</option>
          </select>
        </div>
        <button class="submit-btn" @click="handleSubmit" :disabled="!form.stock_symbol || loading">
          <span v-if="!loading">Launch Research →</span>
          <span v-else class="spinner"></span>
        </button>
      </div>
      <div class="options-row">
        <label class="checkbox-label">
          <input type="checkbox" v-model="form.enable_debate" />
          <span class="checkmark"></span>
          Enable Cross-Debate (analysts challenge each other's conclusions)
        </label>
      </div>
      <div v-if="error" class="error-msg">{{ error }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive } from 'vue'
import { useResearch } from '@/composables/useResearch'

const { loading, error, startResearch } = useResearch()

const form = reactive({
  stock_symbol: '',
  stock_name: '',
  market: 'a' as 'a' | 'us',
  enable_debate: false,
})

function handleSubmit() {
  if (form.stock_symbol) startResearch({ ...form })
}
</script>

<style scoped>
.stock-search { width: 100%; }
.search-card {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 24px;
  transition: border-color 0.3s;
}
.search-card:focus-within { border-color: var(--accent-green); }

.search-row { display: flex; gap: 12px; align-items: flex-end; }
.input-group { display: flex; flex-direction: column; gap: 6px; }
.input-group label {
  font-family: var(--font-mono); font-size: 10px; letter-spacing: 2px;
  color: var(--text-muted);
}
.input-group input, .input-group select {
  background: var(--bg-secondary); border: 1px solid var(--border);
  border-radius: var(--radius-sm); padding: 10px 14px;
  color: var(--text-primary); font-family: var(--font-mono); font-size: 14px;
  outline: none; transition: border-color 0.2s;
}
.input-group input:focus, .input-group select:focus { border-color: var(--accent-green); }
.input-group input::placeholder { color: var(--text-muted); }
.main-input { flex: 2; }
.market-select select { cursor: pointer; appearance: none; min-width: 130px; }

.submit-btn {
  background: linear-gradient(135deg, #00c853, #00e676);
  color: #000; border: none; border-radius: var(--radius-sm);
  padding: 10px 28px; font-family: var(--font-mono); font-size: 13px;
  font-weight: 600; cursor: pointer; transition: all 0.2s;
  white-space: nowrap; letter-spacing: 1px;
}
.submit-btn:hover:not(:disabled) {
  box-shadow: var(--glow-green); transform: translateY(-1px);
}
.submit-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.options-row { margin-top: 16px; }
.checkbox-label {
  display: flex; align-items: center; gap: 10px;
  font-size: 12px; color: var(--text-secondary); cursor: pointer;
}
.checkbox-label input[type="checkbox"] {
  width: 16px; height: 16px; accent-color: var(--accent-green);
  cursor: pointer;
}

.error-msg {
  margin-top: 12px; padding: 8px 14px; background: rgba(255,61,90,0.1);
  border: 1px solid rgba(255,61,90,0.3); border-radius: var(--radius-sm);
  color: var(--accent-red); font-size: 12px;
}

.spinner {
  display: inline-block; width: 16px; height: 16px;
  border: 2px solid rgba(0,0,0,0.2); border-top-color: #000;
  border-radius: 50%; animation: spin 0.6s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
