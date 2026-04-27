// API 由 config.js 提供

// ── i18n ──
const AGENT_LANG = {
  en: {
    searchLabel: '检索输入', questionLabel: '核心问题（选填）',
    searchBtn: '▶ SEARCH', ready: '— READY —',
    eventsLabel: '抽取事件', modelLabel: '分析模型', depthLabel: '分析深度',
    fast: '快速分析', deep: '深度辩论', multiModel: '多模型对辩',
    analyzeBtn: '▶ ANALYZE',
    tabSearch: '检索结果', tabEvents: '事件链', tabDebate: '辩论过程',
    reportTitle: '预测报告', status: '状态', waitingAnalysis: '等待分析',
    answerLabel: '核心问题回答', stageLabel: '当前阶段',
    scenariosLabel: '情景预测', mostLikely: '最可能发生',
    turningLabel: '关键转折点', convergenceLabel: '辩论收敛分析',
    timelineLabel: '时间线预测', riskLabel: '高风险节点',
    recLabel: '行动建议', confidenceLabel: '置信度',
    evidenceLabel: '支撑证据', counterLabel: '反面证据',
    disagreeLabel: '分歧点', limitsLabel: '不确定性说明',
    execLabel: '执行摘要',
    followupBtn: '⬡ 深度追问 →', pdfBtn: '↓ PDF', wordBtn: '↓ Word',
    followupTitle: '⬡ 深度追问', followupPlaceholder: '输入追问或按住说话...',
    sendBtn: '发送', ultimateBtn: '⬡ 生成终极报告',
    roleplay: '角色模拟', multiModelMode: '模型对抗',
    btnLabel: '中文',
  },
  zh: {
    searchLabel: '检索输入', questionLabel: '核心问题（选填）',
    searchBtn: '▶ 检索', ready: '— 就绪 —',
    eventsLabel: '抽取事件', modelLabel: '分析模型', depthLabel: '分析深度',
    fast: '快速分析', deep: '深度辩论', multiModel: '多模型对辩',
    analyzeBtn: '▶ 分析选中事件',
    tabSearch: '检索结果', tabEvents: '事件链', tabDebate: '辩论过程',
    reportTitle: '预测报告', status: '状态', waitingAnalysis: '等待分析',
    answerLabel: '核心问题回答', stageLabel: '当前阶段',
    scenariosLabel: '情景预测', mostLikely: '最可能发生',
    turningLabel: '关键转折点', convergenceLabel: '辩论收敛分析',
    timelineLabel: '时间线预测', riskLabel: '高风险节点',
    recLabel: '行动建议', confidenceLabel: '置信度',
    evidenceLabel: '支撑证据', counterLabel: '反面证据',
    disagreeLabel: '分歧点', limitsLabel: '不确定性说明',
    execLabel: '执行摘要',
    followupBtn: '⬡ 深度追问 →', pdfBtn: '↓ PDF', wordBtn: '↓ Word',
    followupTitle: '⬡ 深度追问', followupPlaceholder: '输入追问或按住说话...',
    sendBtn: '发送', ultimateBtn: '⬡ 生成终极报告',
    roleplay: '角色模拟', multiModelMode: '模型对抗',
    btnLabel: 'English',
  }
};

let agentLang = localStorage.getItem('spatial_lang') || 'zh';

function toggleAgentLang() {
  agentLang = agentLang === 'en' ? 'zh' : 'en';
  localStorage.setItem('spatial_lang', agentLang);
  applyAgentLang();
  if (window._updateNavLang) window._updateNavLang(agentLang);
}

function applyAgentLang() {
  const L = AGENT_LANG[agentLang];
  // Left panel labels
  document.querySelectorAll('.panel-label').forEach((el, i) => {
    const keys = ['searchLabel', 'questionLabel', null, null, 'eventsLabel', 'modelLabel', 'depthLabel'];
    if (keys[i] && L[keys[i]]) el.textContent = L[keys[i]];
  });
  // Buttons
  const searchBtn = document.getElementById('search-btn');
  if (searchBtn && !searchBtn.disabled) searchBtn.textContent = L.searchBtn;
  const analyzeBtn = document.getElementById('analyze-btn');
  if (analyzeBtn && !analyzeBtn.disabled) analyzeBtn.textContent = L.analyzeBtn;
  // Center tabs
  const centerTabs = document.querySelectorAll('.center-tab');
  const tabKeys = ['tabSearch', 'tabEvents', 'tabDebate'];
  centerTabs.forEach((el, i) => { if (tabKeys[i]) el.textContent = L[tabKeys[i]]; });
  // Right panel report labels
  document.querySelectorAll('#right-panel .report-label').forEach(el => {
    const text = el.textContent.trim();
    // Map current text to key
    const map = {
      '状态': 'status', 'Status': 'status',
      '核心问题回答': 'answerLabel', 'Core Answer': 'answerLabel',
      '当前阶段': 'stageLabel', 'Current Stage': 'stageLabel',
      '情景预测': 'scenariosLabel', 'Scenarios': 'scenariosLabel',
      '最可能发生': 'mostLikely', 'Most Likely': 'mostLikely',
      '关键转折点': 'turningLabel', 'Turning Points': 'turningLabel',
      '辩论收敛分析': 'convergenceLabel', 'Convergence': 'convergenceLabel',
      '时间线预测': 'timelineLabel', 'Timeline': 'timelineLabel',
      '高风险节点': 'riskLabel', 'High Risk': 'riskLabel',
      '行动建议': 'recLabel', 'Recommendations': 'recLabel',
      '置信度': 'confidenceLabel', 'Confidence': 'confidenceLabel',
      '支撑证据': 'evidenceLabel', 'Evidence': 'evidenceLabel',
      '反面证据': 'counterLabel', 'Counter Evidence': 'counterLabel',
      '分歧点': 'disagreeLabel', 'Disagreements': 'disagreeLabel',
      '不确定性说明': 'limitsLabel', 'Limitations': 'limitsLabel',
      '执行摘要': 'execLabel', 'Executive Summary': 'execLabel',
      '预测报告': 'reportTitle', 'Report': 'reportTitle',
    };
    const key = map[text];
    if (key && L[key]) el.textContent = L[key];
  });
  // Depth buttons
  document.querySelectorAll('.depth-opt').forEach(el => {
    const d = el.dataset.depth;
    if (d === 'fast') el.textContent = L.fast;
    else if (d === 'deep') el.textContent = L.deep;
    else if (d === 'multi') el.textContent = L.multiModel;
  });
  // Mode tabs
  document.querySelectorAll('.mode-tab').forEach(el => {
    if (el.dataset.mode === 'roleplay') el.textContent = L.roleplay;
    else if (el.dataset.mode === 'multi_model') el.textContent = L.multiModelMode;
  });
  // Followup
  const fInput = document.getElementById('followup-input');
  if (fInput) fInput.placeholder = L.followupPlaceholder;
  const fHeader = document.querySelector('#followup-header > span');
  if (fHeader) fHeader.textContent = L.followupTitle;
  // Lang button
  const langBtn = document.getElementById('agent-lang-btn');
  if (langBtn) langBtn.textContent = L.btnLabel;
}

// ── State ──
let currentMode = 'roleplay';
let events = [];
let selectedEventIds = [];
let stanceChart = null;

// ── Mode Tabs ──
document.querySelectorAll('.mode-tab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.mode-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentMode = btn.dataset.mode;
  });
});

// ── Model Select ──
let currentModel = 'kimi';
const MODEL_LABELS = {
  kimi: 'Kimi', deepseek: 'DeepSeek', gpt: 'GPT-4o', claude: 'Claude', gemini: 'Gemini'
};

async function loadModels() {
  try {
    const res = await fetch(`${API}/agent/models`);
    const data = await res.json();
    const available = data.models || [];
    const container = document.getElementById('model-select');
    const allModels = ['kimi', 'deepseek', 'gpt', 'claude', 'gemini'];
    container.innerHTML = allModels.map(m => {
      const enabled = available.includes(m);
      const active = m === currentModel;
      return `<div class="model-opt ${active ? 'active' : ''} ${!enabled ? 'disabled' : ''}"
                   data-model="${m}"
                   onclick="${enabled ? `selectModel(this)` : ''}"
                   style="flex:1;min-width:60px;border:1px solid ${active ? 'var(--red)' : 'var(--border-hi)'};
                   color:${active ? 'var(--bright)' : enabled ? 'var(--muted)' : 'var(--dim)'};
                   font-size:10px;padding:7px 4px;cursor:${enabled ? 'pointer' : 'not-allowed'};
                   letter-spacing:1px;text-align:center;opacity:${enabled ? '1' : '0.4'}">${MODEL_LABELS[m] || m}</div>`;
    }).join('');
  } catch(e) {}
}

function selectModel(el) {
  document.querySelectorAll('.model-opt').forEach(d => {
    d.classList.remove('active');
    d.style.borderColor = 'var(--border-hi)';
    d.style.color = 'var(--muted)';
  });
  el.classList.add('active');
  el.style.borderColor = 'var(--red)';
  el.style.color = 'var(--bright)';
  currentModel = el.dataset.model;
}

loadModels();

// ── Depth Select ──
let currentDepth = 'fast';
let useMultiModel = false;

function selectDepth(el) {
  document.querySelectorAll('.depth-opt').forEach(d => {
    d.classList.remove('active');
    d.style.borderColor = 'var(--border-hi)';
    d.style.color = 'var(--muted)';
  });
  el.classList.add('active');
  el.style.borderColor = 'var(--red)';
  el.style.color = 'var(--bright)';
  currentDepth = el.dataset.depth;
  useMultiModel = false;
  document.getElementById('multi-model-info').style.display = 'none';
}

async function selectMultiModel(el) {
  document.querySelectorAll('.depth-opt').forEach(d => {
    d.classList.remove('active');
    d.style.borderColor = 'var(--border-hi)';
    d.style.color = 'var(--muted)';
  });
  el.classList.add('active');
  el.style.borderColor = '#ff6600';
  el.style.color = '#ff6600';
  currentDepth = 'deep';
  useMultiModel = true;

  // Show model assignment preview
  const info = document.getElementById('multi-model-info');
  info.style.display = 'block';
  info.textContent = 'Loading model assignment...';
  try {
    const res = await fetch(`${API}/agent/model-assignment`);
    const data = await res.json();
    const labels = { hawk: '鹰派', dove: '鸽派', devil: '魔鬼', judge: '裁判' };
    info.innerHTML = Object.entries(data).map(([role, model]) =>
      `<span class="model-tag model-${model.toLowerCase()}">${labels[role] || role} → ${model}</span>`
    ).join(' ');
  } catch (e) {
    info.textContent = 'Failed to load assignment';
  }
}

// ── Center Tabs ──
document.querySelectorAll('.center-tab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.center-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
    document.getElementById('pane-' + btn.dataset.tab).style.display = 'block';
  });
});

// ── Search ──
async function doSearch() {
  const query = document.getElementById('search-input').value.trim();
  if (!query) return;

  const btn = document.getElementById('search-btn');
  const status = document.getElementById('search-status');
  btn.disabled = true;
  status.textContent = '▶ 检索中...';

  try {
    const res = await fetch(`${API}/agent/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, max_results: 10 }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    status.textContent = `✓ ${data.search_count} 条结果，抽取 ${data.event_count} 个事件`;
    btn.disabled = false;

    // 渲染检索结果
    const pane = document.getElementById('pane-search');
    if (data.results.length === 0) {
      pane.innerHTML = '<div class="empty-state">— 未找到相关结果 —</div>';
    } else {
      pane.innerHTML = data.results.map(r => `
        <div class="search-item">
          <div class="si-title">${r.title}</div>
          <div class="si-snippet">${r.snippet}</div>
          <div class="si-source">${r.source} · ${r.published_date || ''}
            <a href="${r.url}" target="_blank">[链接]</a>
          </div>
        </div>
      `).join('');
    }

    // 更新事件列表
    events = data.events || [];
    selectedEventIds = events.map(ev => ev.id);
    renderEventList();

    // 渲染事件到中间面板
    const evPane = document.getElementById('pane-events');
    if (events.length === 0) {
      evPane.innerHTML = '<div class="empty-state">— 未抽取到事件 —</div>';
    } else {
      evPane.innerHTML = events.map(ev => `
        <div class="search-item">
          <div class="si-title">${ev.title}</div>
          <div class="si-snippet">${ev.summary}</div>
          <div class="si-source">
            ${ev.location_name || ev.location || ''} · ${ev.date_time || ev.event_time || ''} · ${ev.event_type || ''}
            · 重要性 ${ev.severity}/5 · 置信度 ${Math.round((ev.confidence || 0) * 100)}%
          </div>
          <div class="si-source">主体: ${(ev.actors || []).join(', ')}</div>
          <div class="si-source"><a href="${ev.source_url || '#'}" target="_blank">[来源: ${ev.source_name || ''}]</a></div>
        </div>
      `).join('');
    }

    // 自动切换到检索结果 tab
    document.querySelectorAll('.center-tab').forEach(b => b.classList.remove('active'));
    document.querySelector('.center-tab[data-tab="search"]').classList.add('active');
    document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
    pane.style.display = 'block';

  } catch (e) {
    status.textContent = '✕ 错误: ' + (e.message || 'unknown');
    btn.disabled = false;
  }
}

// ── Analyze (SSE streaming) ──
async function doAnalyze() {
  if (selectedEventIds.length === 0) {
    document.getElementById('search-status').textContent = '✕ 请先选择事件';
    return;
  }

  const selectedEvents = events.filter(ev => selectedEventIds.includes(ev.id));
  const depth = currentDepth;
  const btn = document.getElementById('analyze-btn');
  const searchBtn = document.getElementById('search-btn');
  const status = document.getElementById('search-status');
  btn.disabled = true;
  searchBtn.disabled = true;

  const debateContent = document.getElementById('debate-content');
  debateContent.innerHTML = '';
  const allDebateEntries = [];

  // Switch to debate tab immediately
  document.querySelectorAll('.center-tab').forEach(b => b.classList.remove('active'));
  document.querySelector('.center-tab[data-tab="debate"]').classList.add('active');
  document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
  document.getElementById('pane-debate').style.display = 'block';

  status.textContent = `▶ 正在连接分析引擎...`;

  try {
    const res = await fetch(`${API}/agent/analyze/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        events: selectedEvents, mode: useMultiModel ? 'multi_model' : currentMode, depth,
        model: currentModel,
        question: (document.getElementById('question-input').value || '').trim()
      }),
    });

    if (!res.ok) throw new Error(await res.text());

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let stepCount = 0;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop(); // keep incomplete line

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const jsonStr = line.slice(6);
        let chunk;
        try { chunk = JSON.parse(jsonStr); } catch { continue; }

        if (chunk.type === 'model_assignment') {
          const labels = { hawk: '鹰派', dove: '鸽派', devil: '魔鬼', judge: '裁判' };
          const banner = document.createElement('div');
          banner.className = 'model-assignment-banner stream-in';
          banner.innerHTML = '多模型对辩 — ' + Object.entries(chunk.assignment).map(([role, model]) =>
            `<span class="model-label model-${model.toLowerCase()}">${labels[role] || role}: ${model}</span>`
          ).join(' ');
          debateContent.appendChild(banner);

        } else if (chunk.type === 'debate') {
          stepCount++;
          const d = chunk.entry;
          allDebateEntries.push(d);
          status.textContent = `▶ ${d.label} — ${d.name}`;

          // Append debate card with animation
          const card = document.createElement('div');
          card.className = `agent-msg ${d.role} stream-in`;
          const modelTag = d.model_used
            ? `<span class="model-label model-${(d.model_used || '').toLowerCase()}">${d.model_used}</span>`
            : '';
          const scoreTag = d.stance_score > 0
            ? `<span class="score-tag">立场 ${d.stance_score}/10 · 置信 ${d.confidence}%</span>`
            : '';
          const concession = d.concession
            ? `<div class="concession">让步：${d.concession}</div>`
            : '';
          card.innerHTML = `
            <div class="agent-name">◆ ${d.name} ${modelTag} ${scoreTag}</div>
            <div class="agent-text">${d.content}</div>
            ${concession}
          `;
          debateContent.appendChild(card);
          card.scrollIntoView({ behavior: 'smooth', block: 'end' });

          // Update stance chart live
          if (chunk.stance_history) {
            renderStanceChart(chunk.stance_history);
          }

        } else if (chunk.type === 'status') {
          status.textContent = `▶ ${chunk.message}`;

        } else if (chunk.type === 'report') {
          console.log('[SSE] Report received:', chunk.report ? 'OK' : 'EMPTY');
          renderReport(chunk.report);
          if (chunk.stance_history) renderStanceChart(chunk.stance_history);
          // Scroll right panel to top to make report visible
          document.getElementById('right-panel').scrollTop = 0;

        } else if (chunk.type === 'error') {
          status.textContent = `✕ ${chunk.message}`;

        } else if (chunk.type === 'done') {
          status.textContent = `✓ 分析完成（${stepCount} 步）`;
          // Save for followup
          window._lastDebate = allDebateEntries;
          window._followupHistory = [];
          document.getElementById('followup-open-btn').style.display = 'block';
          document.getElementById('wargame-btn').style.display = 'block';
          document.getElementById('export-btns').style.display = 'flex';
          document.querySelector('.status-dot').className = 'status-dot active';
          document.querySelector('.status-dot').parentElement.innerHTML =
            '<span class="status-dot active"></span>分析完成';
        }
      }
    }
  } catch (e) {
    status.textContent = '✕ 分析失败: ' + (e.message || 'unknown');
  }

  btn.disabled = false;
  searchBtn.disabled = false;
}

// ── Render report (extracted for reuse) ──
function renderReport(rpt) {
  if (!rpt) return;
  window._lastReport = rpt;

  // Voice assistant auto-announce
  if (typeof vaAnnounceResult === 'function') vaAnnounceResult(rpt);

  // Update status to show report is ready
  document.querySelector('.status-dot').className = 'status-dot active';
  document.querySelector('.status-dot').parentElement.innerHTML =
    '<span class="status-dot active"></span>报告已生成';

  const answerSection = document.getElementById('rpt-answer-section');
  if (rpt.answer && rpt.answer.trim()) {
    answerSection.style.display = 'block';
    document.getElementById('rpt-answer').textContent = rpt.answer;
  } else {
    answerSection.style.display = 'none';
  }

  // Executive summary
  const execSection = document.getElementById('rpt-exec-section');
  if (rpt.executive_summary && rpt.executive_summary.trim()) {
    execSection.style.display = 'block';
    document.getElementById('rpt-exec').textContent = rpt.executive_summary;
  } else {
    execSection.style.display = 'none';
  }

  document.getElementById('rpt-stage').textContent = rpt.current_stage || '—';

  // Scenarios with tiered probability visualization
  const scenarios = rpt.scenarios || [];
  if (scenarios.length > 0) {
    document.getElementById('rpt-scenarios').innerHTML = scenarios.map(s => {
      const tier = s.probability >= 35 ? 'high' : s.probability >= 20 ? 'med' : 'low';
      return `
        <div class="scenario-item">
          <div class="scenario-header">
            <span class="scenario-name">${s.name}</span>
            <span class="scenario-prob scenario-prob-${tier}">${s.probability}%</span>
          </div>
          <div class="scenario-bar"><div class="scenario-fill scenario-fill-${tier}" style="width:${s.probability}%"></div></div>
          ${s.description ? `<div class="scenario-desc">${s.description}</div>` : ''}
          ${s.indicators ? `<div class="scenario-indicators">WATCH: ${s.indicators}</div>` : ''}
        </div>`;
    }).join('');
  } else {
    document.getElementById('rpt-scenarios').textContent = rpt.predicted_next || '—';
  }

  document.getElementById('rpt-most-likely').textContent = rpt.most_likely || '—';

  // Turning points as conditional alert blocks
  const turning = rpt.turning_points || [];
  document.getElementById('rpt-turning').innerHTML = turning.length > 0
    ? turning.map(t => `<div class="turning-point"><span class="turning-point-icon">IF</span><span>${t}</span></div>`).join('')
    : '<span class="report-value">—</span>';

  document.getElementById('rpt-convergence').textContent = rpt.convergence || '—';

  // Timeline
  const timelineSection = document.getElementById('rpt-timeline-section');
  const timeline = rpt.timeline || [];
  if (timeline.length > 0) {
    timelineSection.style.display = 'block';
    document.getElementById('rpt-timeline').innerHTML = timeline.map(t =>
      `<div class="timeline-item">
        <span class="timeline-period">${t.period}</span>
        <span class="timeline-pred">${t.prediction}</span>
      </div>`
    ).join('');
  } else {
    timelineSection.style.display = 'none';
  }

  // High-risk nodes as chips
  const riskNodes = rpt.high_risk_nodes || [];
  document.getElementById('rpt-risk').innerHTML = riskNodes.length > 0
    ? `<div class="risk-chips">${riskNodes.map(n => `<span class="risk-chip">${n}</span>`).join('')}</div>`
    : '—';

  // Recommendations
  const recSection = document.getElementById('rpt-rec-section');
  const recs = rpt.recommendations || [];
  if (recs.length > 0) {
    recSection.style.display = 'block';
    document.getElementById('rpt-recommendations').innerHTML = recs.map(r =>
      `<div class="rec-item">${r}</div>`
    ).join('');
  } else {
    recSection.style.display = 'none';
  }

  // Confidence as ring gauge
  const conf = rpt.confidence || 0;
  const confPct = Math.round(conf * 100);
  const circumference = 2 * Math.PI * 20;
  const offset = circumference - (confPct / 100) * circumference;
  document.getElementById('rpt-confidence').innerHTML = `
    <div class="confidence-gauge">
      <div class="confidence-ring">
        <svg width="48" height="48" viewBox="0 0 48 48">
          <circle class="confidence-ring-bg" cx="24" cy="24" r="20"/>
          <circle class="confidence-ring-fill" cx="24" cy="24" r="20"
                  stroke-dasharray="${circumference}" stroke-dashoffset="${offset}"/>
        </svg>
        <span class="confidence-pct">${confPct}</span>
      </div>
      <span class="confidence-label-text">OVERALL CONFIDENCE</span>
    </div>`;
  // Hide the old bar
  const oldBar = document.getElementById('rpt-conf-bar');
  if (oldBar) oldBar.parentElement.style.display = 'none';

  // Evidence as structured list
  document.getElementById('rpt-evidence').innerHTML =
    (rpt.evidence || []).map(e => `<div class="evidence-item">${e}</div>`).join('') || '<span class="report-value">—</span>';

  // Counter evidence
  const counterSection = document.getElementById('rpt-counter-section');
  const counter = rpt.counter_evidence || [];
  if (counter.length > 0) {
    counterSection.style.display = 'block';
    document.getElementById('rpt-counter').innerHTML = counter.map(c =>
      `<div class="counter-item">${c}</div>`
    ).join('');
  } else {
    counterSection.style.display = 'none';
  }

  // Disagreements
  document.getElementById('rpt-disagree').innerHTML =
    (rpt.disagreements || []).map(d => `<div class="disagree-item">${d}</div>`).join('') || '<div class="disagree-item">—</div>';

  // Limitations
  document.getElementById('rpt-limits').innerHTML =
    (rpt.limitations || []).map(l => `<div class="limitation-item">${l}</div>`).join('') || '<span class="report-value">—</span>';
}

// ── Stance Chart ──
function renderStanceChart(stanceHistory) {
  const chartBox = document.getElementById('stance-chart-box');
  if (!stanceHistory || (!stanceHistory.hawk && !stanceHistory.dove)) {
    chartBox.style.display = 'none';
    return;
  }

  chartBox.style.display = 'block';
  const hawk = stanceHistory.hawk || [];
  const dove = stanceHistory.dove || [];
  const labels = hawk.map((_, i) => `R${i + 1}`);

  if (stanceChart) stanceChart.destroy();

  const ctx = document.getElementById('stance-chart').getContext('2d');
  stanceChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: '鹰派',
          data: hawk,
          borderColor: '#ff4444',
          backgroundColor: 'rgba(255,68,68,0.1)',
          borderWidth: 2,
          pointRadius: 4,
          pointBackgroundColor: '#ff4444',
          tension: 0.3,
        },
        {
          label: '鸽派',
          data: dove,
          borderColor: '#44aaff',
          backgroundColor: 'rgba(68,170,255,0.1)',
          borderWidth: 2,
          pointRadius: 4,
          pointBackgroundColor: '#44aaff',
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: { color: '#8a8aaa', font: { family: "'Courier New', monospace", size: 10 } },
        },
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#52526a', font: { family: "'Courier New', monospace", size: 10 } },
        },
        y: {
          min: 0, max: 10,
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: {
            color: '#52526a',
            font: { family: "'Courier New', monospace", size: 10 },
            stepSize: 2,
            callback: v => {
              if (v === 10) return '升级';
              if (v === 5) return '中立';
              if (v === 0) return '缓和';
              return v;
            },
          },
        },
      },
    },
  });
}

// ── Event selection ──
function toggleEvent(id) {
  const idx = selectedEventIds.indexOf(id);
  if (idx >= 0) {
    selectedEventIds.splice(idx, 1);
  } else {
    selectedEventIds.push(id);
  }
  renderEventList();
}

function renderEventList() {
  const list = document.getElementById('event-list');
  if (events.length === 0) {
    list.innerHTML = '<div class="empty-state">— 暂无事件 —</div>';
    return;
  }
  list.innerHTML = events.map(ev => `
    <div class="event-card ${selectedEventIds.includes(ev.id) ? 'selected' : ''}"
         onclick="toggleEvent('${ev.id}')">
      <div class="ev-title">${ev.title}</div>
      <div class="ev-meta">${ev.date_time || ev.event_time || ''} · ${ev.location_name || ev.location || ''}</div>
      <span class="ev-severity severity-${ev.severity >= 4 ? 'high' : ev.severity >= 2 ? 'mid' : 'low'}">
        SEV ${ev.severity || '?'}
      </span>
    </div>
  `).join('');
}

// ── Followup Modal ──
function openFollowup() {
  const modal = document.getElementById('followup-modal');
  modal.style.display = 'block';

  // 填充模型选择
  const select = document.getElementById('followup-model');
  if (select.options.length === 0) {
    const models = ['kimi', 'deepseek', 'gpt', 'claude', 'gemini'];
    const labels = { kimi: 'Kimi', deepseek: 'DeepSeek', gpt: 'GPT-4o', claude: 'Claude', gemini: 'Gemini' };
    models.forEach(m => {
      const opt = document.createElement('option');
      opt.value = m;
      opt.textContent = labels[m] || m;
      if (m === currentModel) opt.selected = true;
      select.appendChild(opt);
    });
  }

  // 初始消息
  const chat = document.getElementById('followup-chat');
  if (chat.children.length === 0) {
    const rpt = window._lastReport || {};
    chat.innerHTML = `<div class="chat-msg ai"><div class="chat-label">初始报告摘要</div>${rpt.summary || rpt.current_stage || '分析完成'}</div>`;

    // 快捷追问
    renderSuggestions(rpt);
  }
}

function closeFollowup() {
  document.getElementById('followup-modal').style.display = 'none';
}

function renderSuggestions(data) {
  const container = document.getElementById('followup-suggestions');
  const suggestions = data.suggestions || [];
  // 默认建议
  const defaults = suggestions.length > 0 ? suggestions : [
    '若美国军事介入会怎样？',
    '若联合国介入调停呢？',
    '对中国有什么影响？'
  ];
  container.innerHTML = defaults.map(s =>
    `<button class="suggest-btn" onclick="askSuggestion(this)">${s}</button>`
  ).join('');
}

function askSuggestion(btn) {
  document.getElementById('followup-input').value = btn.textContent;
  sendFollowup();
}

async function sendFollowup() {
  const input = document.getElementById('followup-input');
  const question = input.value.trim();
  if (!question) return;
  input.value = '';

  const chat = document.getElementById('followup-chat');
  const model = document.getElementById('followup-model').value;

  // 显示用户消息
  chat.innerHTML += `<div class="chat-msg user"><div class="chat-label">追问</div>${question}</div>`;
  chat.scrollTop = chat.scrollHeight;

  // 显示加载
  chat.innerHTML += `<div class="chat-msg ai" id="followup-loading"><div class="chat-label">分析中...</div>▶ 思考中...</div>`;
  chat.scrollTop = chat.scrollHeight;

  // 构建上下文
  const rpt = window._lastReport || {};
  const context = JSON.stringify(rpt, null, 2).substring(0, 2000);

  try {
    const res = await fetch(`${API}/agent/followup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        context,
        history: window._followupHistory || [],
        model
      }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    // 移除加载
    document.getElementById('followup-loading').remove();

    // 显示回答
    let answerHtml = data.answer || '无法回答';
    if (data.probability_change) {
      answerHtml += `<div style="margin-top:6px;color:var(--yellow);font-size:10px">⚡ 概率调整：${data.probability_change}</div>`;
    }
    chat.innerHTML += `<div class="chat-msg ai"><div class="chat-label">${model.toUpperCase()}</div>${answerHtml}</div>`;
    chat.scrollTop = chat.scrollHeight;

    // 保存对话历史
    window._followupHistory.push({ role: 'user', content: question });
    window._followupHistory.push({ role: 'ai', content: data.answer || '' });

    // 更新快捷追问
    renderSuggestions(data);

    // 追问超过 2 轮后显示"生成终极报告"按钮
    if (window._followupHistory.length >= 4) {
      document.getElementById('gen-ultimate-btn').style.display = 'block';
    }

  } catch (e) {
    document.getElementById('followup-loading').remove();
    chat.innerHTML += `<div class="chat-msg ai" style="color:var(--red)">✕ 追问失败: ${e.message || 'unknown'}</div>`;
    chat.scrollTop = chat.scrollHeight;
  }
}

async function generateUltimate() {
  const btn = document.getElementById('gen-ultimate-btn');
  btn.disabled = true;
  btn.textContent = '▶ 生成中...';

  const model = document.getElementById('followup-model').value;
  const rpt = window._lastReport || {};
  const evSummary = events.map(e => `${e.title}（${e.event_time}，${e.location}）`).join('；');

  try {
    const res = await fetch(`${API}/agent/ultimate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        initial_report: rpt,
        followup_history: window._followupHistory || [],
        events_summary: evSummary,
        model
      }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    // 更新右栏报告为终极版
    const ultimateRpt = data.report || {};
    window._lastReport = ultimateRpt;

    // 标记为终极报告
    document.querySelector('#right-panel .panel-label').textContent = '⬡ 终极报告';

    // 重新渲染报告
    const answerSection = document.getElementById('rpt-answer-section');
    if (ultimateRpt.answer && ultimateRpt.answer.trim()) {
      answerSection.style.display = 'block';
      document.getElementById('rpt-answer').textContent = ultimateRpt.answer;
    }
    document.getElementById('rpt-stage').textContent = ultimateRpt.current_stage || '—';

    const scenarios = ultimateRpt.scenarios || [];
    if (scenarios.length > 0) {
      document.getElementById('rpt-scenarios').innerHTML = scenarios.map(s => `
        <div style="margin-bottom:8px">
          <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:3px">
            <span style="color:var(--bright)">${s.name}</span>
            <span style="color:var(--red)">${s.probability}%</span>
          </div>
          <div class="confidence-bar"><div class="confidence-fill" style="width:${s.probability}%"></div></div>
          <div style="font-size:9px;color:var(--muted);margin-top:2px">${s.description || ''}</div>
        </div>
      `).join('');
    }
    document.getElementById('rpt-most-likely').textContent = ultimateRpt.most_likely || '—';
    document.getElementById('rpt-turning').innerHTML = (ultimateRpt.turning_points || []).map(t => `<div style="margin-bottom:4px;color:var(--yellow)">⚡ ${t}</div>`).join('') || '—';
    document.getElementById('rpt-convergence').textContent = ultimateRpt.convergence || '—';
    document.getElementById('rpt-risk').textContent = (ultimateRpt.high_risk_nodes || []).join('、') || '—';
    const conf = ultimateRpt.confidence || 0;
    document.getElementById('rpt-confidence').textContent = Math.round(conf * 100) + '%';
    document.getElementById('rpt-conf-bar').style.width = Math.round(conf * 100) + '%';
    document.getElementById('rpt-evidence').innerHTML = (ultimateRpt.evidence || []).map(e => `<div style="margin-bottom:4px">· ${e}</div>`).join('') || '—';
    document.getElementById('rpt-disagree').innerHTML = (ultimateRpt.disagreements || []).map(d => `<div class="disagree-item">· ${d}</div>`).join('') || '—';
    document.getElementById('rpt-limits').innerHTML = (ultimateRpt.limitations || []).map(l => `<div style="margin-bottom:4px">· ${l}</div>`).join('') || '—';

    // 弹窗提示
    const chat = document.getElementById('followup-chat');
    chat.innerHTML += `<div class="chat-msg ai" style="border-left-color:var(--green)"><div class="chat-label" style="color:var(--green)">系统</div>✓ 终极报告已生成，右栏已更新</div>`;
    chat.scrollTop = chat.scrollHeight;

    btn.textContent = '✓ 已生成';

    // 在弹窗里显示终极报告导出按钮
    const exportDiv = document.createElement('div');
    exportDiv.style.cssText = 'display:flex;gap:6px;margin-top:8px';
    exportDiv.innerHTML = `
      <button class="action-btn secondary" onclick="exportReport('ultimate','pdf')" style="flex:1">↓ 终极PDF</button>
      <button class="action-btn secondary" onclick="exportReport('ultimate','word')" style="flex:1">↓ 终极Word</button>
    `;
    btn.parentNode.insertBefore(exportDiv, btn.nextSibling);

  } catch (e) {
    btn.disabled = false;
    btn.textContent = '⬡ 生成终极报告';
    const chat = document.getElementById('followup-chat');
    chat.innerHTML += `<div class="chat-msg ai" style="color:var(--red)">✕ 生成失败: ${e.message}</div>`;
  }
}

async function exportReport(type, format) {
  format = format || 'pdf';
  const rpt = window._lastReport || {};
  const question = (document.getElementById('question-input').value || '').trim();
  const metadata = {
    model: currentModel,
    depth: currentDepth,
    question: question,
    is_ultimate: type === 'ultimate',
  };

  try {
    const endpoint = format === 'word' ? '/agent/export/word' : '/agent/export/pdf';
    const ext = format === 'word' ? '.docx' : '.pdf';
    const res = await fetch(`${API}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ report: rpt, metadata }),
    });
    if (!res.ok) throw new Error(await res.text());
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `研判报告_${new Date().toISOString().substring(0, 10)}${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    alert('导出失败: ' + (e.message || 'unknown'));
  }
}

// ═══════════════════════════════════════
// Voice Assistant "小峥" — Wake Word + Intent Dispatch
// ═══════════════════════════════════════

const VA_WAKE_WORDS = [
  '小峥', '峥嵘', '助手',
  // 语音识别常见误听变体
  '小正', '小征', '小陈', '小郑', '小整', '小蒸', '小真',
  '小镇', '小振', '小珍', '小挣', '小筝', '小争',
  '肖峥', '肖正', '肖陈', '肖郑',
];
let _vaActive = false;       // voice assistant mode on/off
let _vaRecognition = null;   // SpeechRecognition instance
let _vaTtsAudio = null;      // current TTS audio
let _vaProcessing = false;   // processing an intent
let _vaSearching = false;    // search in progress, block analyze

function toggleVoiceAssistant() {
  if (_vaActive) {
    _vaStop();
  } else {
    _vaStart();
  }
}

// ── Push-to-talk: hold Space to speak ──
let _vaPttActive = false;

document.addEventListener('keydown', (e) => {
  // Space key = push-to-talk (only when not typing in an input)
  if (e.code === 'Space' && !_vaPttActive && !_isInputFocused()) {
    e.preventDefault();
    _vaPttActive = true;
    _vaPttStart();
  }
});

document.addEventListener('keyup', (e) => {
  if (e.code === 'Space' && _vaPttActive) {
    e.preventDefault();
    _vaPttActive = false;
    _vaPttStop();
  }
});

function _isInputFocused() {
  const el = document.activeElement;
  return el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable);
}

function _vaPttStart() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return;

  // Stop any playing TTS
  if (_vaTtsAudio) { _vaTtsAudio.pause(); _vaTtsAudio = null; }

  const btn = document.getElementById('va-btn');
  btn.classList.add('va-active');

  if (!_vaRecognition) {
    _vaRecognition = new SR();
    _vaRecognition.lang = 'zh-CN';
    _vaRecognition.continuous = false;  // single utterance
    _vaRecognition.interimResults = false;
    _vaRecognition.maxAlternatives = 1;
  }

  _vaRecognition.onresult = (event) => {
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) {
        const text = event.results[i][0].transcript.trim();
        console.log('[VA-PTT] Heard:', text);
        _vaCorrectAndHandle(text);
      }
    }
  };

  _vaRecognition.onerror = (event) => {
    if (event.error !== 'no-speech' && event.error !== 'aborted') {
      console.warn('[VA-PTT] Error:', event.error);
    }
  };

  _vaRecognition.onend = () => {
    document.getElementById('va-btn').classList.remove('va-active');
  };

  _vaShowBubble('按住空格说话...', 2000);
  try { _vaRecognition.start(); } catch (e) {}
}

function _vaPttStop() {
  if (_vaRecognition) {
    try { _vaRecognition.stop(); } catch (e) {}
  }
  document.getElementById('va-btn').classList.remove('va-active');
}

function _vaStart() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    _vaShowBubble('浏览器不支持语音识别', 3000);
    return;
  }

  _vaActive = true;
  const btn = document.getElementById('va-btn');
  btn.classList.add('va-active');
  document.getElementById('va-icon-mic').style.display = 'none';
  document.getElementById('va-icon-stop').style.display = 'block';
  _vaShowBubble('语音助手已开启\n直接说指令，如"搜伊朗核设施"');

  _vaRecognition = new SR();
  _vaRecognition.lang = 'zh-CN';
  _vaRecognition.continuous = true;
  _vaRecognition.interimResults = false;
  _vaRecognition.maxAlternatives = 1;

  _vaRecognition.onresult = (event) => {
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) {
        const text = event.results[i][0].transcript.trim();
        console.log('[VA] Raw heard:', text);
        _vaCorrectAndHandle(text);
      }
    }
  };

  _vaRecognition.onerror = (event) => {
    console.warn('[VA] Error:', event.error);
    if (event.error === 'no-speech' || event.error === 'aborted') return;
    _vaShowBubble('识别出错: ' + event.error, 3000);
  };

  _vaRecognition.onend = () => {
    // Auto-restart if still active (continuous listening)
    if (_vaActive && !_vaProcessing) {
      try { _vaRecognition.start(); } catch (e) {}
    }
  };

  try {
    _vaRecognition.start();
  } catch (e) {
    _vaShowBubble('无法启动语音识别', 3000);
    _vaStop();
  }
}

function _vaStop() {
  _vaActive = false;
  const btn = document.getElementById('va-btn');
  btn.classList.remove('va-active', 'va-processing', 'va-speaking');
  document.getElementById('va-icon-mic').style.display = 'block';
  document.getElementById('va-icon-stop').style.display = 'none';

  if (_vaRecognition) {
    try { _vaRecognition.stop(); } catch (e) {}
    _vaRecognition = null;
  }
  if (_vaTtsAudio) {
    _vaTtsAudio.pause();
    _vaTtsAudio = null;
  }
  _vaHideBubble();
}

// ── Wake word detection + intent handling ──

// Action keywords — if utterance contains any of these, treat as command
const VA_ACTION_WORDS = [
  '搜', '搜索', '查', '查一下', '找', '检索',
  '分析', '分析一下', '启动', '开始',
  '模型', '切换', '选', '用',
  '全选', '事件', '选中',
  '推演', '加入', '添加',
  '概率', '多少', '百分比',
  '报告', '摘要', '结论', '读',
  '语言', '英文', '中文',
  '追问', '问', '问一下',
  '停', '关闭', '停止',
];

// ── Speech correction (fix misrecognized Chinese) ──
async function _vaCorrectAndHandle(rawText) {
  if (_vaProcessing) {
    console.log('[VA] Busy, dropping:', rawText);
    return;
  }
  if (!rawText || rawText.length < 2) return;

  // Try local match first — if it matches, skip correction (save time)
  let command = rawText;
  for (const w of VA_WAKE_WORDS) {
    command = command.replace(new RegExp(w + '[,，。、\\s]*'), '');
  }
  command = command.replace(/[小肖][峥正征陈郑整蒸真镇振珍挣筝争政证症帧][,，。、\s]*/g, '');
  command = command.trim();

  const localIntent = _vaMatchLocal(command);
  if (localIntent) {
    // Local match succeeded even with raw text, no correction needed
    console.log('[VA] Local match (no correction needed):', command);
    _vaHandleUtterance(rawText);
    return;
  }

  // No local match — send to backend for correction, then try local match again
  try {
    const res = await fetch(`${API}/agent/voice/correct`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: rawText }),
    });
    if (res.ok) {
      const data = await res.json();
      const corrected = data.corrected || rawText;
      if (corrected !== rawText) {
        console.log('[VA] Corrected:', rawText, '→', corrected);
        _vaShowBubble(`"${corrected}"`, 1500);
      }
      // Try local match on corrected text
      const correctedLocal = _vaMatchLocal(corrected);
      if (correctedLocal) {
        console.log('[VA] Local match after correction:', correctedLocal.action);
        _vaProcessLocalIntent(correctedLocal);
      } else {
        _vaHandleUtterance(corrected);
      }
    } else {
      _vaHandleUtterance(rawText);
    }
  } catch (e) {
    _vaHandleUtterance(rawText);
  }
}

// ── Local fast commands (no API call, instant execution) ──
const VA_LOCAL_COMMANDS = [
  { patterns: ['搜索', '搜一下', '查一下', '搜'], extract: (cmd, patterns) => {
    let q = cmd;
    for (const p of patterns) q = q.replace(p, '');
    return q.trim() ? { action: 'search', params: { query: q.trim() }, reply: '' } : null;
  }},
  { patterns: ['全选事件', '全选', '选中所有'], extract: () => ({ action: 'select_all_events', params: {}, reply: '' }) },
  { patterns: ['加入推演', '添加推演', '加到推演'], extract: () => ({ action: 'add_to_wargame', params: {}, reply: '' }) },
  { patterns: ['切换语言', '换英文', '换中文'], extract: () => ({ action: 'switch_language', params: {}, reply: '' }) },
  { patterns: ['概率多少', '概率是多少', '当前概率'], extract: () => ({ action: 'read_probability', params: {}, reply: '' }) },
  { patterns: ['停止', '关闭', '停'], extract: () => ({ action: 'stop', params: {}, reply: '语音助手已关闭' }) },
  { patterns: ['快速分析', '开始分析'], extract: () => ({ action: 'analyze', params: { depth: 'fast' }, reply: '' }) },
  { patterns: ['深度分析', '深度辩论'], extract: () => ({ action: 'analyze', params: { depth: 'deep' }, reply: '' }) },
];

// Try to match a local command (no API call needed)
function _vaMatchLocal(command) {
  for (const rule of VA_LOCAL_COMMANDS) {
    for (const p of rule.patterns) {
      if (command.includes(p)) {
        return rule.extract(command, rule.patterns);
      }
    }
  }
  // Model selection: "用DeepSeek" / "用GPT"
  const modelMatch = command.match(/用\s*(kimi|deepseek|gpt|claude|gemini)/i);
  if (modelMatch) {
    return { action: 'select_model', params: { model: modelMatch[1].toLowerCase() }, reply: '' };
  }
  return null;
}

function _vaHandleUtterance(text) {
  // Drop if already processing (prevents stale results leaking in)
  if (_vaProcessing) {
    console.log('[VA] Busy, dropping:', text);
    return;
  }

  // Strip wake word if present
  let command = text;
  for (const w of VA_WAKE_WORDS) {
    command = command.replace(new RegExp(w + '[,，。、\\s]*'), '');
  }
  command = command.replace(/[小肖][峥正征陈郑整蒸真镇振珍挣筝争政证症帧][,，。、\s]*/g, '');
  command = command.trim();

  if (!command || command.length < 2) {
    console.log('[VA] Too short, ignoring:', text);
    return;
  }

  console.log('[VA] Processing:', command);

  // Try local fast match first (instant, no API call)
  const localIntent = _vaMatchLocal(command);
  if (localIntent) {
    console.log('[VA] Local match:', localIntent.action);
    _vaProcessLocalIntent(localIntent);
    return;
  }

  // Fall back to API intent recognition
  _vaProcessIntent(command);
}

async function _vaProcessLocalIntent(intent) {
  // Fast path: execute immediately, no API call, minimal/no TTS
  _vaProcessing = true;
  if (_vaRecognition) {
    try { _vaRecognition.stop(); } catch (e) {}
  }

  const btn = document.getElementById('va-btn');
  btn.classList.remove('va-active');
  btn.classList.add('va-processing');

  // Execute
  await _vaExecuteAction(intent);

  // For action commands: just show brief bubble, no TTS (faster)
  if (intent.action === 'stop') {
    _vaShowBubble('已关闭', 2000);
    _vaSpeakShort('已关闭');
    setTimeout(_vaStop, 1500);
    _vaProcessing = false;
    return;
  }

  if (intent.action === 'read_probability') {
    // This one needs TTS to read the result
    await _vaSpeakAndResume(intent.reply || '暂无概率数据');
    return;
  }

  // For execution commands (search, analyze, select): brief feedback then resume
  const quickMsg = {
    search: '开始搜索',
    analyze: '开始分析',
    select_all_events: '已全选',
    add_to_wargame: '已添加',
    switch_language: '已切换',
    select_model: '已切换模型',
  }[intent.action] || '好的';

  _vaShowBubble(quickMsg, 2000);
  _vaSpeakShort(quickMsg);

  // Resume listening after a short delay
  btn.classList.remove('va-processing');
  _vaProcessing = false;
  if (_vaActive) {
    btn.classList.add('va-active');
    setTimeout(() => {
      if (_vaActive && _vaRecognition) {
        try { _vaRecognition.start(); } catch (e) {}
      }
    }, 1000);
  }
}

async function _vaProcessIntent(command) {
  _vaProcessing = true;
  const btn = document.getElementById('va-btn');
  btn.classList.remove('va-active');
  btn.classList.add('va-processing');
  _vaShowBubble(`"${command}"\n正在理解...`);

  // Pause recognition while processing
  if (_vaRecognition) {
    try { _vaRecognition.stop(); } catch (e) {}
  }

  try {
    // Build context from current report
    const report = window._lastReport || {};
    const ctx = report.summary || report.executive_summary || '';

    const res = await fetch(`${API}/agent/voice/intent`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: command, context: ctx }),
    });
    const intent = await res.json();
    console.log('[VA] Intent:', intent);

    // Show reply bubble
    _vaShowBubble(intent.reply || '好的');

    // Execute the action (may update intent.reply)
    await _vaExecuteAction(intent);

    // Speak the reply
    await _vaSpeakAndResume(intent.reply || '好的');

  } catch (e) {
    console.error('[VA] Intent failed:', e);
    _vaShowBubble('识别出错，请再试');
    _vaSpeakAndResume('识别出错，请再试一次');
  }
}

async function _vaExecuteAction(intent) {
  const action = intent.action;
  const params = intent.params || {};

  switch (action) {
    case 'search': {
      const query = params.query || '';
      if (query) {
        document.getElementById('search-input').value = query;
        if (params.question) {
          document.getElementById('question-input').value = params.question;
        }
        // Trigger search and wait for it to complete before accepting next command
        _vaSearching = true;
        doSearch();
        // doSearch is async — mark searching done after a delay
        // (doSearch updates UI when done, we just need to block analyze during search)
        setTimeout(() => { _vaSearching = false; }, 1000);
      }
      break;
    }

    case 'analyze': {
      // Don't analyze if search is still running
      if (_vaSearching) {
        intent.reply = '请等搜索完成后再分析';
        break;
      }
      // Select model if specified
      if (params.model) {
        const modelBtns = document.querySelectorAll('#model-select button, #model-select .model-opt');
        modelBtns.forEach(b => {
          if (b.dataset.model === params.model) b.click();
        });
      }
      // Select depth if specified
      if (params.depth) {
        const depthBtns = document.querySelectorAll('.depth-opt');
        depthBtns.forEach(b => {
          if (b.dataset.depth === params.depth) b.click();
        });
      }
      // Start analysis
      doAnalyze();
      break;
    }

    case 'select_model': {
      if (params.model) {
        const modelBtns = document.querySelectorAll('#model-select button, #model-select .model-opt');
        modelBtns.forEach(b => {
          if (b.dataset.model === params.model) b.click();
        });
      }
      break;
    }

    case 'select_all_events': {
      const checkboxes = document.querySelectorAll('#event-list input[type="checkbox"]');
      checkboxes.forEach(cb => { cb.checked = true; cb.dispatchEvent(new Event('change')); });
      break;
    }

    case 'add_to_wargame': {
      if (typeof addToWargame === 'function') addToWargame();
      break;
    }

    case 'followup': {
      // Open followup modal and ask
      if (typeof openFollowup === 'function') openFollowup();
      const input = document.getElementById('followup-input');
      if (input && params.question) {
        input.value = params.question;
        if (typeof sendFollowup === 'function') sendFollowup();
      }
      break;
    }

    case 'read_probability': {
      // Read latest probability from the report
      const report = window._lastReport || {};
      const scenarios = report.scenarios || [];
      if (scenarios.length > 0) {
        const top = scenarios[0];
        intent.reply = `最可能的情景是${top.name}，概率${top.probability}%`;
      } else {
        intent.reply = '目前没有概率数据，请先运行分析';
      }
      break;
    }

    case 'read_report': {
      const report = window._lastReport || {};
      const summary = report.summary || report.executive_summary || '';
      if (summary) {
        intent.reply = summary.substring(0, 200);
      } else {
        intent.reply = '目前没有分析报告';
      }
      break;
    }

    case 'switch_language': {
      if (typeof toggleAgentLang === 'function') toggleAgentLang();
      break;
    }

    case 'chat':
      // Pure conversation — reply is already set by AI, just speak it
      _vaShowBubble(intent.reply || '');
      break;

    case 'stop': {
      intent.reply = '好的，语音助手已关闭';
      setTimeout(_vaStop, 2000); // stop after speaking
      break;
    }

    case 'unknown':
    default:
      // Treat as chat fallback
      break;
  }
}

// ── TTS helpers ──

async function _vaSpeakAndResume(text) {
  const btn = document.getElementById('va-btn');
  btn.classList.remove('va-processing');
  btn.classList.add('va-speaking');

  await _vaSpeakText(text);

  btn.classList.remove('va-speaking');
  _vaProcessing = false;

  // Resume listening
  if (_vaActive) {
    btn.classList.add('va-active');
    _vaShowBubble('继续说指令...');
    if (_vaRecognition) {
      try { _vaRecognition.start(); } catch (e) {}
    } else {
      _vaStart();
    }
  }
}

function _vaSpeakShort(text) {
  // Quick browser TTS for short confirmations
  if (!window.speechSynthesis) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'zh-CN';
  u.rate = 1.2;
  window.speechSynthesis.speak(u);
}

async function _vaSpeakText(text) {
  if (!text) return;

  // Try OpenAI TTS first, fallback to browser
  try {
    const res = await fetch(`${API}/agent/tts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: text.substring(0, 1000), voice: 'nova' }),
    });
    if (res.ok) {
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      return new Promise(resolve => {
        _vaTtsAudio = new Audio(url);
        _vaTtsAudio.onended = () => { URL.revokeObjectURL(url); resolve(); };
        _vaTtsAudio.onerror = () => { URL.revokeObjectURL(url); _vaBrowserTTS(text).then(resolve); };
        _vaTtsAudio.play().catch(() => _vaBrowserTTS(text).then(resolve));
      });
    }
  } catch (e) {}

  return _vaBrowserTTS(text);
}

function _vaBrowserTTS(text) {
  return new Promise(resolve => {
    if (!window.speechSynthesis) { resolve(); return; }
    const u = new SpeechSynthesisUtterance(text.substring(0, 500));
    u.lang = 'zh-CN';
    u.rate = 1.1;
    u.onend = resolve;
    u.onerror = resolve;
    window.speechSynthesis.speak(u);
  });
}

// ── Bubble UI ──

let _vaBubbleTimer = null;

function _vaShowBubble(text, autoHideMs) {
  const bubble = document.getElementById('va-bubble');
  bubble.innerHTML = text.split('\n').map(l => `<div class="va-bubble-text">${l}</div>`).join('');
  bubble.style.display = 'block';
  if (_vaBubbleTimer) clearTimeout(_vaBubbleTimer);
  if (autoHideMs) {
    _vaBubbleTimer = setTimeout(_vaHideBubble, autoHideMs);
  }
}

function _vaHideBubble() {
  document.getElementById('va-bubble').style.display = 'none';
  if (_vaBubbleTimer) { clearTimeout(_vaBubbleTimer); _vaBubbleTimer = null; }
}

// ── Legacy voice functions (keep for followup modal mic button) ──

function startVoice() {
  // Redirect old mic button to voice assistant
  if (!_vaActive) _vaStart();
}

function stopVoice() {
  // no-op, voice assistant handles its own lifecycle
}

// ── Auto-broadcast analysis results via TTS ──

function vaAnnounceResult(report) {
  if (!_vaActive) return; // only announce if voice mode is on
  const summary = report.summary || '';
  if (summary) {
    _vaShowBubble('分析完成：' + summary.substring(0, 80));
    _vaSpeakText('分析完成。' + summary.substring(0, 200));
  }
}


// ═══════════════════════════════════════
// Add to Wargame (战略推演联动)
// ═══════════════════════════════════════

async function addToWargame() {
  const btn = document.getElementById('wargame-btn');
  btn.disabled = true;
  btn.textContent = '▶ 推送中...';

  const report = window._lastReport || {};
  const query = document.getElementById('search-input').value.trim();
  const question = document.getElementById('question-input').value.trim();

  // If we came from a topic, push back to that topic instead of creating new one
  const linkedId = window._linkedTopicId;

  // Build topic name from query or question
  const name = window._linkedTopicName || question || query || '未命名专题';
  const keywords = query.split(/[\s,，]+/).filter(w => w.length > 1);

  try {
    const res = await fetch(`${API}/topics/from-analysis`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name,
        keywords,
        query,
        report,
        debate: window._lastDebate || [],
        model_used: currentModel,
        existing_topic_id: linkedId || null,
      }),
    });
    const data = await res.json();
    btn.textContent = '✓ 跳转中...';
    btn.style.borderColor = '#22cc66';
    btn.style.color = '#22cc66';

    const targetId = data.topic_id || linkedId;
    setTimeout(() => {
      location.href = `../topics.html?id=${targetId}`;
    }, 800);

  } catch (e) {
    console.error('Failed to add to wargame:', e);
    btn.textContent = '✕ 失败';
    setTimeout(() => { btn.textContent = '⬡ 加入推演 →'; btn.disabled = false; }, 2000);
  }
}


// ═══════════════════════════════════════
// Analysis History
// ═══════════════════════════════════════

async function loadAnalysisHistory() {
  try {
    const res = await fetch(`${API}/agent/history`);
    const history = await res.json();
    const container = document.getElementById('analysis-history');

    if (!history || history.length === 0) {
      container.innerHTML = '<div style="color:var(--dim);font-size:9px;padding:8px;text-align:center">暂无记录</div>';
      return;
    }

    container.innerHTML = history.map(h => {
      const report = h.report || {};
      const summary = report.summary || report.current_stage || h.query || '—';
      const date = (h.analyzed_at || '').substring(0, 16);
      return `
        <div class="history-item" onclick="loadHistoryItem(${h.id})">
          <div class="history-query">${h.query || '无标题'}</div>
          <div class="history-meta">${date} · ${h.model_used || '?'} · ${h.depth || 'fast'}</div>
          <div class="history-summary">${summary.substring(0, 40)}...</div>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.error('Failed to load history:', e);
  }
}

async function loadHistoryItem(id) {
  try {
    const res = await fetch(`${API}/agent/history`);
    const history = await res.json();
    const item = history.find(h => h.id === id);
    if (!item || !item.report) return;

    // Render the saved report
    renderReport(item.report);

    // Switch to debate tab
    document.querySelectorAll('.center-tab').forEach(b => b.classList.remove('active'));
    document.querySelector('.center-tab[data-tab="debate"]').classList.add('active');
    document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
    document.getElementById('pane-debate').style.display = 'block';

    // Show status
    document.getElementById('search-status').textContent = `历史记录: ${item.query || '—'} (${(item.analyzed_at || '').substring(0, 10)})`;
  } catch (e) {
    console.error('Failed to load history item:', e);
  }
}


// ── Init ──
renderEventList();
applyAgentLang();
loadAnalysisHistory();

// Auto-fill from URL params (coming from topics page)
(function() {
  const params = new URLSearchParams(location.search);
  const q = params.get('q');
  const topicId = params.get('topic_id');
  const topicName = params.get('topic_name');
  if (q) {
    document.getElementById('search-input').value = q;
    // Store topic linkage for "push to wargame" later
    window._linkedTopicId = topicId ? parseInt(topicId) : null;
    window._linkedTopicName = topicName || '';
    // Show hint
    document.getElementById('search-status').textContent =
      `来自推演专题：${topicName || q}`;
  }
})();

console.log('[INTEL] Agent module loaded — v7 topic-linked');
