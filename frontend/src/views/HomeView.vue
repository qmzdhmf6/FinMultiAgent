<template>
  <div class="home">
    <!-- Hero -->
    <section class="hero">
      <div class="hero-badge">AI-POWERED RESEARCH</div>
      <h1>Multi-Agent<br><span class="gradient-text">Financial Research</span></h1>
      <p class="hero-desc">
        Four specialized AI analysts debate and synthesize findings into
        a comprehensive research report — powered by real-time market data.
      </p>
      <div class="hero-stats">
        <div class="stat"><span class="stat-num">4</span><span class="stat-label">Analysts</span></div>
        <div class="stat-div"></div>
        <div class="stat"><span class="stat-num">5</span><span class="stat-label">Data Sources</span></div>
        <div class="stat-div"></div>
        <div class="stat"><span class="stat-num">&lt;90s</span><span class="stat-label">Per Report</span></div>
      </div>
    </section>

    <!-- Analyst Cards -->
    <section class="analysts">
      <div class="section-label">ANALYST TEAM</div>
      <div class="analyst-grid">
        <div v-for="a in agents" :key="a.id" class="analyst-card" :style="{ '--accent': a.color }">
          <div class="card-glow"></div>
          <div class="card-inner">
            <div class="agent-avatar">{{ a.icon }}</div>
            <h3>{{ a.name }}</h3>
            <p class="agent-role">{{ a.role }}</p>
            <p class="agent-desc">{{ a.desc }}</p>
            <div class="agent-tags">
              <span v-for="t in a.tags" :key="t" class="tag">{{ t }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Search -->
    <section class="search-section">
      <div class="section-label">START RESEARCH</div>
      <StockSearch />
    </section>

    <!-- Flow -->
    <section class="flow-section">
      <div class="section-label">PIPELINE</div>
      <div class="flow-steps">
        <div v-for="(s, i) in steps" :key="s.title" class="flow-step">
          <div class="step-num">{{ i + 1 }}</div>
          <div class="step-icon">{{ s.icon }}</div>
          <div class="step-title">{{ s.title }}</div>
          <div class="step-desc">{{ s.desc }}</div>
          <div v-if="i < steps.length - 1" class="step-line"></div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import StockSearch from '@/components/StockSearch.vue'

const agents = [
  { id: 'value', icon: '💎', name: 'Value Investor', role: 'Fundamental Analysis', color: '#448aff',
    desc: 'Deep value assessment through PE/PB/ROE/FCF analysis. Seeks margin of safety and intrinsic value.',
    tags: ['DCF', 'PE/PB', 'ROE', 'FCF'] },
  { id: 'growth', icon: '🚀', name: 'Growth Hunter', role: 'Growth & Innovation', color: '#00e676',
    desc: 'Identifies high-growth opportunities through TAM analysis, revenue trends, and market expansion.',
    tags: ['CAGR', 'TAM', 'R&D', 'Market Share'] },
  { id: 'tech', icon: '📊', name: 'Technical Analyst', role: 'Price & Momentum', color: '#ffab00',
    desc: 'Real-time MACD/RSI/Bollinger analysis with support/resistance levels and volume profiling.',
    tags: ['MACD', 'RSI', 'Trend', 'Volume'] },
  { id: 'macro', icon: '🌐', name: 'Macro Economist', role: 'Top-Down Analysis', color: '#b388ff',
    desc: 'Evaluates macro conditions: GDP, CPI, monetary policy, industry cycles, and capital flows.',
    tags: ['GDP/PMI', 'CPI', 'Policy', 'FX'] },
]

const steps = [
  { icon: '📡', title: 'Data Collection', desc: '5-source real-time data acquisition' },
  { icon: '🔍', title: 'Parallel Analysis', desc: '4 analysts process data simultaneously' },
  { icon: '⚔️', title: 'Cross-Debate', desc: 'Analysts challenge each other\'s findings' },
  { icon: '📝', title: 'Synthesis', desc: 'Editor-in-chief produces final report' },
]
</script>

<style scoped>
.home { max-width: 1100px; margin: 0 auto; }

/* ─── Hero ───────────────────── */
.hero { text-align: center; padding: 48px 0 36px; }
.hero-badge {
  display: inline-block; font-family: var(--font-mono); font-size: 10px; letter-spacing: 3px;
  color: var(--accent-green); border: 1px solid rgba(0,230,118,0.3);
  padding: 4px 14px; border-radius: 20px; margin-bottom: 20px;
}
.hero h1 {
  font-size: 48px; font-weight: 700; line-height: 1.15; margin-bottom: 16px;
}
.gradient-text {
  background: linear-gradient(135deg, var(--accent-green) 0%, var(--accent-cyan) 50%, var(--accent-blue) 100%);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.hero-desc { font-size: 15px; color: var(--text-secondary); max-width: 560px; margin: 0 auto 32px; line-height: 1.6; }
.hero-stats { display: flex; align-items: center; justify-content: center; gap: 0; }
.stat { display: flex; flex-direction: column; padding: 0 32px; }
.stat-num { font-family: var(--font-mono); font-size: 28px; font-weight: 700; color: var(--text-primary); }
.stat-label { font-size: 11px; color: var(--text-muted); letter-spacing: 1px; margin-top: 2px; }
.stat-div { width: 1px; height: 36px; background: var(--border); }

/* ─── Section Label ──────────── */
.section-label {
  font-family: var(--font-mono); font-size: 10px; letter-spacing: 3px;
  color: var(--text-muted); margin-bottom: 16px; padding-left: 2px;
}

/* ─── Analyst Cards ──────────── */
.analysts { margin-bottom: 48px; }
.analyst-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
}
@media (max-width: 900px) { .analyst-grid { grid-template-columns: repeat(2, 1fr); } }

.analyst-card {
  position: relative; background: var(--bg-card);
  border: 1px solid var(--border); border-radius: var(--radius);
  overflow: hidden; transition: all 0.3s ease;
}
.analyst-card:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px var(--accent);
}
.card-glow {
  position: absolute; top: -40px; right: -40px; width: 120px; height: 120px;
  background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
  opacity: 0.06; transition: opacity 0.3s;
}
.analyst-card:hover .card-glow { opacity: 0.12; }
.card-inner { position: relative; padding: 20px; }
.agent-avatar { font-size: 32px; margin-bottom: 10px; }
.analyst-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 2px; }
.agent-role { font-size: 11px; color: var(--text-muted); font-family: var(--font-mono); letter-spacing: 1px; margin-bottom: 10px; }
.agent-desc { font-size: 12px; color: var(--text-secondary); line-height: 1.6; margin-bottom: 12px; }
.agent-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.tag {
  font-family: var(--font-mono); font-size: 10px; padding: 2px 8px;
  background: rgba(255,255,255,0.04); border: 1px solid var(--border);
  border-radius: 3px; color: var(--text-secondary);
}

/* ─── Search ──────────────────── */
.search-section { margin-bottom: 48px; }

/* ─── Flow ────────────────────── */
.flow-section { margin-bottom: 48px; }
.flow-steps { display: flex; gap: 0; }
.flow-step {
  flex: 1; position: relative; text-align: center;
  padding: 24px 16px; background: var(--bg-card);
  border: 1px solid var(--border); border-radius: var(--radius);
}
.flow-step + .flow-step { margin-left: -1px; border-radius: 0; }
.flow-step:first-child { border-radius: var(--radius) 0 0 var(--radius); }
.flow-step:last-child { border-radius: 0 var(--radius) var(--radius) 0; }
.step-num {
  font-family: var(--font-mono); font-size: 11px; color: var(--text-muted);
  margin-bottom: 6px; letter-spacing: 1px;
}
.step-icon { font-size: 24px; margin-bottom: 8px; }
.step-title { font-size: 13px; font-weight: 600; margin-bottom: 4px; }
.step-desc { font-size: 11px; color: var(--text-secondary); }
.step-line {
  position: absolute; top: 50%; right: -8px; width: 16px; height: 1px;
  background: var(--border); z-index: 2;
}
@media (max-width: 700px) {
  .flow-steps { flex-direction: column; gap: 8px; }
  .flow-step { border-radius: var(--radius) !important; }
  .flow-step + .flow-step { margin-left: 0; }
  .step-line { display: none; }
}
</style>
