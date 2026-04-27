// ═══════════════════════════════════════
// 战略推演 — Topics + Timeline + Predictions
// ═══════════════════════════════════════

let currentTopicId = null;
let topicData = null;
let topicModel = 'deepseek';

// ── i18n ──
const T_LANG = {
  en: {
    list: 'TOPICS', scores: 'MODEL PERFORMANCE', empty: '← Select or create a topic',
    timeline: 'TIMELINE', predictions: 'PREDICTIONS', retrospect: 'MODEL RETROSPECT',
    predict: '▶ RUN PREDICTION', scan: '▶ SCAN SIGNALS', delete: 'DELETE', create: '+ NEW TOPIC',
    snapshot: 'SNAPSHOT', monitor: 'MONITOR',
    probCurve: 'PROBABILITY TREND', signals: 'DISCOVERED SIGNALS',
    scanning: '▶ Scanning...', noSignals: 'No signals yet',
    namePh: 'Topic name (e.g. US-Iran Conflict)', kwPh: 'Keywords, comma separated',
    events: 'events', preds: 'predictions', accuracy: 'ACCURACY',
    hit: 'HIT', miss: 'MISS', pending: 'AWAITING', retroBtn: 'RETROSPECT',
    predicting: '▶ Predicting...', retrospecting: '▶ Analyzing...',
    noEvents: 'No events matching this topic', noPreds: 'No predictions yet',
    btnLabel: 'English',
  },
  zh: {
    list: '专题列表', scores: '模型表现', empty: '← 选择或新建一个专题',
    timeline: '时间轴', predictions: '预测记录', retrospect: '模型自省',
    predict: '▶ 发起预测', scan: '▶ 扫描信号', delete: '删除', create: '+ 新建专题',
    snapshot: '单次快照', monitor: '持续监控',
    probCurve: '概率趋势', signals: '发现的信号',
    scanning: '▶ 正在扫描...', noSignals: '暂无信号',
    namePh: '专题名称（如：美伊冲突）', kwPh: '关键词，逗号分隔（如：伊朗,以色列,导弹）',
    events: '事件', preds: '次预测', accuracy: '准确率',
    hit: '命中', miss: '未命中', pending: '待验证', retroBtn: '回溯验证',
    predicting: '▶ 正在预测...', retrospecting: '▶ 正在回溯分析...',
    noEvents: '该专题下无匹配事件', noPreds: '暂无预测记录',
    btnLabel: 'English',
  }
};
let tLang = localStorage.getItem('spatial_lang') || 'zh';

function toggleTopicLang() {
  tLang = tLang === 'en' ? 'zh' : 'en';
  localStorage.setItem('spatial_lang', tLang);
  applyTopicLang();
  if (window._updateNavLang) window._updateNavLang(tLang);
}

function applyTopicLang() {
  const L = T_LANG[tLang];
  const _set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
  const _ph = (id, val) => { const el = document.getElementById(id); if (el) el.placeholder = val; };

  // Tab buttons
  const tabs = document.querySelectorAll('.tl-tab');
  if (tabs[0]) tabs[0].textContent = L.list;
  if (tabs[1]) tabs[1].textContent = L.scores || '数据总览';

  _set('t-label-scores', L.scores);
  _set('t-label-empty', L.empty);
  _set('t-label-timeline', L.timeline);
  _set('t-label-predictions', L.predictions);
  _set('t-label-retrospect', L.retrospect);
  _set('t-label-curve', L.probCurve);
  _set('t-label-signals', L.signals);
  _set('t-label-evolution', L.evolution || '系统进化');
  _set('create-topic-btn', L.create);
  _set('predict-btn', L.predict);
  _set('scan-btn', L.scan);
  _set('delete-topic-btn', L.delete);
  _ph('new-topic-name', L.namePh);
  _ph('new-topic-keywords', L.kwPh);
  _set('topic-lang-btn', L.btnLabel);
}

// ── Load topics list ──
async function loadTopics() {
  try {
    const res = await fetch(`${API}/topics`);
    const topics = await res.json();
    console.log('[TOPICS] Loaded:', topics.length, 'topics');
    const list = document.getElementById('topic-list');
    if (!list) { console.error('[TOPICS] topic-list element not found!'); return; }
    const L = T_LANG[tLang];

    if (topics.length === 0) {
      list.innerHTML = `<div class="topic-empty-hint">${L.empty}</div>`;
      return;
    }

    list.innerHTML = topics.map(t => {
      // Determine risk level from prediction count and events
      const riskClass = t.prediction_count > 2 ? 'risk-active' : t.event_count > 10 ? 'risk-watch' : 'risk-new';
      return `
        <div class="topic-card ${t.id === currentTopicId ? 'active' : ''} ${riskClass}" onclick="selectTopic(${t.id})">
          <button class="topic-delete-x" onclick="event.stopPropagation();quickDelete(${t.id})" title="删除">✕</button>
          <div class="topic-card-top">
            <div class="topic-card-name">${t.name}</div>
            <span class="topic-risk-badge ${riskClass}">${t.prediction_count > 2 ? '活跃' : t.event_count > 10 ? '关注' : '新建'}</span>
          </div>
          <div class="topic-card-stats">
            <span>${t.event_count} ${L.events}</span>
            <span>·</span>
            <span>${t.prediction_count} ${L.preds}</span>
          </div>
          <div class="topic-card-kw">${t.keywords.slice(0, 4).join(' · ')}</div>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.error('Failed to load topics:', e);
  }
  loadModelScores();
}

// ── Select topic ──
async function selectTopic(id) {
  currentTopicId = id;
  document.getElementById('topic-empty').style.display = 'none';
  document.getElementById('topic-detail').style.display = 'block';

  try {
    const res = await fetch(`${API}/topics/${id}`);
    topicData = await res.json();

    const L = T_LANG[tLang];

    // Header
    document.getElementById('topic-title').textContent = topicData.topic.name;
    document.getElementById('topic-meta').textContent =
      `${topicData.topic.keywords.join(' · ')} · ${topicData.events.length} ${L.events}`;

    // Load model selector
    topicModel = topicData.topic.default_model || 'deepseek';
    loadTopicModels();

    // Hero probability display
    const probHist = topicData.probability_history || [];
    if (probHist.length > 0) {
      const latest = probHist[probHist.length - 1];
      const prob = latest.probability || 0;
      document.getElementById('hero-prob-value').textContent = prob + '%';
      document.getElementById('hero-prob-value').className = prob >= 60 ? 'hero-prob-high' : prob >= 30 ? 'hero-prob-mid' : 'hero-prob-low';

      if (probHist.length > 1) {
        const prev = probHist[probHist.length - 2].probability || 0;
        const diff = prob - prev;
        const arrow = diff > 0 ? '↑' : diff < 0 ? '↓' : '→';
        const diffClass = diff > 0 ? 'dir-up' : diff < 0 ? 'dir-down' : 'dir-stable';
        document.getElementById('hero-prob-direction').innerHTML = `<span class="${diffClass}">${arrow} ${diff > 0 ? '+' : ''}${diff}%</span>`;
      } else {
        document.getElementById('hero-prob-direction').textContent = '';
      }
    } else {
      document.getElementById('hero-prob-value').textContent = '—';
      document.getElementById('hero-prob-direction').textContent = '';
    }

    // Render all sections
    renderProbCurve(probHist);
    renderSignals(topicData.signals || []);
    renderRelatedAnalyses(topicData.related_analyses || []);
    renderTimeline(topicData.events || [], topicData.predictions || []);
    renderPredictions(topicData.predictions || []);
    renderRetrospectSummary(topicData.predictions || []);
    renderEvolution(topicData.evolution || [], topicData.predictions || []);
    loadTopics();
  } catch (e) {
    console.error('Failed to load topic:', e);
  }
}

// ── Create topic ──
async function createTopic() {
  const name = document.getElementById('new-topic-name').value.trim();
  const kwStr = document.getElementById('new-topic-keywords').value.trim();
  if (!name || !kwStr) return;
  const keywords = kwStr.split(/[,，]/).map(s => s.trim()).filter(Boolean);

  try {
    const res = await fetch(`${API}/topics`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, keywords, mode: 'monitor' }),
    });
    const data = await res.json();
    document.getElementById('new-topic-name').value = '';
    document.getElementById('new-topic-keywords').value = '';
    await loadTopics();
    selectTopic(data.id);
  } catch (e) {
    console.error('Failed to create topic:', e);
  }
}

// ── Delete topic ──
async function deleteTopic() {
  if (!currentTopicId) return;
  await quickDelete(currentTopicId);
}

async function quickDelete(id) {
  await fetch(`${API}/topics/${id}`, { method: 'DELETE' });
  if (currentTopicId === id) {
    currentTopicId = null;
    document.getElementById('topic-detail').style.display = 'none';
    document.getElementById('topic-empty').style.display = 'flex';
  }
  loadTopics();
}

// ── Run prediction ──
async function runPrediction() {
  if (!currentTopicId) return;
  const btn = document.getElementById('predict-btn');
  btn.disabled = true;
  btn.textContent = T_LANG[tLang].predicting;

  try {
    const res = await fetch(`${API}/topics/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: currentTopicId, model: topicModel, depth: 'fast' }),
    });
    await res.json();
    await selectTopic(currentTopicId);
  } catch (e) {
    console.error('Prediction failed:', e);
  }

  btn.disabled = false;
  btn.textContent = T_LANG[tLang].predict;
}

// ── Retrospect ──
async function runRetrospect(predId) {
  const btn = document.querySelector(`[data-retro="${predId}"]`);
  if (btn) { btn.disabled = true; btn.textContent = T_LANG[tLang].retrospecting; }

  try {
    await fetch(`${API}/topics/retrospect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prediction_id: predId }),
    });
    await selectTopic(currentTopicId);
  } catch (e) {
    console.error('Retrospect failed:', e);
  }
}

// ═══════════════════════════════════════
// D3 Horizontal Timeline
// ═══════════════════════════════════════

function renderTimeline(events, predictions) {
  const container = document.getElementById('timeline-container');
  container.innerHTML = '';
  const L = T_LANG[tLang];

  if (!events || events.length === 0) {
    container.innerHTML = `<div class="timeline-empty">${L.noEvents}</div>`;
    return;
  }

  const W = container.clientWidth || 700;
  const predCount = (predictions || []).length;
  const H = predCount > 3 ? 220 : 180; // taller if many predictions
  const margin = { top: 30, right: 40, bottom: 50, left: 40 };

  // Parse dates
  const evData = events.map(e => ({
    ...e,
    date: new Date(e.date_time || '2026-01-01'),
    label: tLang === 'zh' ? (e.title_zh || e.title) : e.title,
  }));
  const predData = (predictions || []).map(p => ({
    ...p,
    date: new Date(p.predicted_at),
    hit: p.status === 'reviewed' && p.accuracy >= 0.6,
    miss: p.status === 'reviewed' && p.accuracy < 0.6,
    reviewed: p.status === 'reviewed',
  }));

  const allDates = [...evData.map(e => e.date), ...predData.map(p => p.date)];
  const xMin = d3.min(allDates);
  const xMax = d3.max(allDates);

  const x = d3.scaleTime()
    .domain([d3.timeDay.offset(xMin, -1), d3.timeDay.offset(xMax, 1)])
    .range([margin.left, W - margin.right]);

  const svg = d3.select(container).append('svg')
    .attr('width', W).attr('height', H);

  // Axis
  svg.append('g')
    .attr('transform', `translate(0,${H - margin.bottom})`)
    .call(d3.axisBottom(x).ticks(6).tickFormat(d3.timeFormat('%m/%d')))
    .selectAll('text').attr('fill', '#52526a').attr('font-size', '9px').attr('font-family', 'Courier New');
  svg.selectAll('.domain, .tick line').attr('stroke', '#1a1a28');

  const timelineY = H - margin.bottom - 50;

  // Timeline line
  svg.append('line')
    .attr('x1', margin.left).attr('x2', W - margin.right)
    .attr('y1', timelineY).attr('y2', timelineY)
    .attr('stroke', '#1a1a28').attr('stroke-width', 1);

  // Event dots — jitter vertically when dates overlap
  const riskColor = r => r === 'high' ? '#ff2233' : r === 'medium' ? '#ff8800' : '#52526a';
  const evSlots = [];
  evData.forEach(d => {
    const ex = x(d.date);
    let row = 0;
    for (let r = 0; r < 5; r++) {
      if (!evSlots.some(s => s.row === r && Math.abs(s.x - ex) < 12)) { row = r; break; }
      row = r + 1;
    }
    evSlots.push({ x: ex, row });
    d._cy = timelineY - row * 12;
  });

  svg.selectAll('.ev-dot')
    .data(evData).enter()
    .append('circle')
    .attr('cx', d => x(d.date)).attr('cy', d => d._cy)
    .attr('r', 5)
    .attr('fill', d => riskColor(d.risk_level))
    .attr('opacity', 0.8)
    .attr('cursor', 'pointer')
    .append('title').text(d => `${d.date_time?.substring(0,10)} — ${d.label?.substring(0,40)}`);

  // Prediction markers (triangles above timeline, staggered to avoid overlap)
  // Sort by date, then stagger vertically when x-positions are too close
  const predSorted = [...predData].sort((a, b) => a.date - b.date);
  const usedSlots = []; // track {x, row} to avoid overlap

  predSorted.forEach((p) => {
    const color = p.hit ? '#22cc66' : p.miss ? '#ff2233' : '#4488ff';
    const symbol = p.hit ? '✓' : p.miss ? '✕' : '▽';
    const px = x(p.date);

    // Find a row that doesn't overlap (check if any used slot is within 30px)
    let row = 0;
    for (let r = 0; r < 6; r++) {
      const conflict = usedSlots.some(s => s.row === r && Math.abs(s.x - px) < 30);
      if (!conflict) { row = r; break; }
      row = r + 1;
    }
    usedSlots.push({ x: px, row });

    const yPos = 55 - row * 22; // stagger upward: 55, 33, 11, ...

    // Dashed line from prediction to timeline
    svg.append('line')
      .attr('x1', px).attr('x2', px)
      .attr('y1', yPos + 10).attr('y2', 75)
      .attr('stroke', color).attr('stroke-width', 1)
      .attr('stroke-dasharray', '3,3').attr('opacity', 0.4);

    // Triangle marker
    svg.append('text')
      .attr('x', px).attr('y', yPos)
      .attr('text-anchor', 'middle')
      .attr('fill', color).attr('font-size', '12px')
      .text(symbol);

    // Label
    svg.append('text')
      .attr('x', px).attr('y', yPos - 6)
      .attr('text-anchor', 'middle')
      .attr('fill', color).attr('font-size', '7px').attr('font-family', 'Courier New')
      .attr('opacity', 0.7)
      .text(p.reviewed ? `${Math.round((p.accuracy||0)*100)}%` : (tLang === 'zh' ? '预测' : 'PRED'));
  });
}

// ═══════════════════════════════════════
// Predictions list
// ═══════════════════════════════════════

function _cleanSummary(report) {
  let text = report.summary || '';
  // If summary looks like raw JSON, use executive_summary instead
  if (text.includes('"answer"') || text.includes('```')) {
    text = report.executive_summary || report.current_stage || '';
  }
  // Truncate
  if (text.length > 200) text = text.substring(0, 200) + '...';
  return text || '—';
}

function renderPredictions(predictions) {
  const list = document.getElementById('prediction-list');
  const L = T_LANG[tLang];

  if (!predictions || predictions.length === 0) {
    list.innerHTML = `<div class="timeline-empty">${L.noPreds}</div>`;
    return;
  }

  list.innerHTML = predictions.map(p => {
    let report = p.report || {};
    if (typeof report === 'string') { try { report = JSON.parse(report); } catch { report = {}; } }
    let scenarios = p.scenarios || report.scenarios || [];
    if (typeof scenarios === 'string') { try { scenarios = JSON.parse(scenarios); } catch { scenarios = []; } }
    const isReviewed = p.status === 'reviewed';
    const accuracy = p.accuracy >= 0 ? Math.round(p.accuracy * 100) : null;
    const brierScore = p.brier_score >= 0 ? p.brier_score : null;
    const brierTag = brierScore !== null
      ? `<span class="pred-tag pred-brier" title="Brier Score (越低越好, 0=完美)">B:${brierScore.toFixed(3)}</span>`
      : '';
    const statusTag = isReviewed
      ? (accuracy >= 60
        ? `<span class="pred-tag pred-hit">${L.hit} ${accuracy}%</span>`
        : `<span class="pred-tag pred-miss">${L.miss} ${accuracy}%</span>`)
      : `<span class="pred-tag pred-pending">${L.pending}</span>`;

    const retroData = p.retrospect ? (typeof p.retrospect === 'string' ? (() => { try { return JSON.parse(p.retrospect); } catch { return null; } })() : p.retrospect) : null;

    return `
      <div class="pred-card ${isReviewed ? (accuracy >= 60 ? 'pred-card-hit' : 'pred-card-miss') : ''}">
        <div class="pred-header">
          <span class="pred-date">${(p.predicted_at || '').substring(0, 16)}</span>
          <span class="pred-model">${p.model_used || 'unknown'}</span>
          ${statusTag}
          ${brierTag}
        </div>
        <div class="pred-summary">${_cleanSummary(report)}</div>
        ${scenarios.length > 0 ? `
          <div class="pred-scenarios">
            ${scenarios.map(s => `
              <div class="pred-scenario-row">
                <span class="pred-scenario-name">${s.name || ''}</span>
                <span class="pred-scenario-prob">${s.probability || 0}%</span>
              </div>
            `).join('')}
          </div>` : ''}
        ${retroData ? `
          <div class="pred-retro">
            <div class="pred-retro-title">回溯分析</div>
            <div class="pred-retro-actual">${retroData.actual_summary || ''}</div>
            ${retroData.lesson ? `<div class="pred-retro-lesson">教训：${retroData.lesson}</div>` : ''}
            ${retroData.model_bias ? `<div class="pred-retro-bias">模型偏差：${retroData.model_bias}</div>` : ''}
          </div>` : `
          <button class="retro-btn" data-retro="${p.id}" onclick="runRetrospect(${p.id})">${isReviewed ? '再次回溯' : L.retroBtn}</button>
        `}
      </div>
    `;
  }).join('');
}

// ═══════════════════════════════════════
// Model retrospect summary
// ═══════════════════════════════════════

function renderRetrospectSummary(predictions) {
  const container = document.getElementById('retrospect-summary');
  const reviewed = (predictions || []).filter(p => p.status === 'reviewed' && p.accuracy >= 0);

  if (reviewed.length === 0) {
    container.innerHTML = '<div class="timeline-empty">暂无回溯数据</div>';
    return;
  }

  const total = reviewed.length;
  const hits = reviewed.filter(p => p.accuracy >= 0.6).length;
  const avgAcc = reviewed.reduce((s, p) => s + p.accuracy, 0) / total;

  // Brier Score average (only from predictions that have it)
  const withBrier = reviewed.filter(p => p.brier_score >= 0);
  const avgBrier = withBrier.length > 0
    ? (withBrier.reduce((s, p) => s + p.brier_score, 0) / withBrier.length)
    : null;
  const brierClass = avgBrier !== null ? (avgBrier <= 0.15 ? 'brier-good' : avgBrier <= 0.3 ? 'brier-ok' : 'brier-bad') : '';

  container.innerHTML = `
    <div class="retro-stats">
      <div class="retro-stat">
        <div class="retro-stat-value">${Math.round(avgAcc * 100)}%</div>
        <div class="retro-stat-label">${T_LANG[tLang].accuracy}</div>
      </div>
      <div class="retro-stat">
        <div class="retro-stat-value">${hits}/${total}</div>
        <div class="retro-stat-label">${T_LANG[tLang].hit}</div>
      </div>
      ${avgBrier !== null ? `
      <div class="retro-stat">
        <div class="retro-stat-value ${brierClass}">${avgBrier.toFixed(3)}</div>
        <div class="retro-stat-label">Brier Score</div>
      </div>` : ''}
    </div>
  `;
}

// ── Model scores ──
async function loadModelScores() {
  try {
    const res = await fetch(`${API}/topics/scores/all`);
    const scores = await res.json();
    const container = document.getElementById('model-scores');
    if (scores.length === 0) {
      container.innerHTML = '<div class="timeline-empty">—</div>';
      return;
    }
    container.innerHTML = scores.map(s => {
      const brier = s.avg_brier != null && s.avg_brier >= 0 ? s.avg_brier.toFixed(3) : null;
      const brierClass = brier ? (parseFloat(brier) <= 0.15 ? 'brier-good' : parseFloat(brier) <= 0.3 ? 'brier-ok' : 'brier-bad') : '';
      return `
        <div class="score-row">
          <span class="score-model">${s.model_used}</span>
          <span class="score-bar-wrap">
            <span class="score-bar-fill" style="width:${Math.round(s.avg_accuracy * 100)}%"></span>
          </span>
          <span class="score-pct">${Math.round(s.avg_accuracy * 100)}%</span>
          ${brier ? `<span class="score-brier ${brierClass}" title="Avg Brier Score (越低越好)">B:${brier}</span>` : ''}
        </div>
      `;
    }).join('');
  } catch (e) {}
}

// ═══════════════════════════════════════
// Model selector
// ═══════════════════════════════════════

const TOPIC_MODEL_LABELS = {
  kimi: 'Kimi', deepseek: 'DeepSeek', gpt: 'GPT-4o', claude: 'Claude', gemini: 'Gemini'
};

async function loadTopicModels() {
  try {
    const res = await fetch(`${API}/agent/models`);
    const data = await res.json();
    const available = data.models || [];
    const container = document.getElementById('topic-model-select');
    container.innerHTML = available.map(m => {
      const active = m === topicModel;
      return `<span class="topic-model-btn ${active ? 'active' : ''}"
                data-model="${m}" onclick="selectTopicModel(this)">${TOPIC_MODEL_LABELS[m] || m}</span>`;
    }).join('');
  } catch(e) {}
}

function selectTopicModel(el) {
  document.querySelectorAll('.topic-model-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
  topicModel = el.dataset.model;
}

// ═══════════════════════════════════════
// Monitor: Scan signals manually
// ═══════════════════════════════════════

async function runScan() {
  if (!currentTopicId) return;
  const btn = document.getElementById('scan-btn');
  btn.disabled = true;
  btn.textContent = T_LANG[tLang].scanning;

  try {
    await fetch(`${API}/topics/monitor/scan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: currentTopicId }),
    });
    await selectTopic(currentTopicId);
  } catch (e) {
    console.error('Scan failed:', e);
  }

  btn.disabled = false;
  btn.textContent = T_LANG[tLang].scan;
}

// ═══════════════════════════════════════
// D3 Probability Curve (monitor mode)
// ═══════════════════════════════════════

function renderProbCurve(probHistory) {
  const container = document.getElementById('prob-curve-container');
  container.innerHTML = '';

  if (!probHistory || probHistory.length === 0) {
    container.innerHTML = `<div class="timeline-empty">${T_LANG[tLang].noSignals}</div>`;
    return;
  }

  const W = container.clientWidth || 700;
  const H = 200;
  const margin = { top: 20, right: 30, bottom: 40, left: 45 };

  const data = probHistory.map(p => {
    // Extract base rate from reasoning if present
    const brMatch = (p.reasoning || '').match(/\[基准率:(\d+)%\]/);
    return {
      date: new Date(p.snapshot_at),
      prob: p.probability,
      reasoning: p.reasoning || '',
      baseRate: brMatch ? parseInt(brMatch[1]) : null,
    };
  });

  const x = d3.scaleTime()
    .domain(d3.extent(data, d => d.date))
    .range([margin.left, W - margin.right]);

  const y = d3.scaleLinear()
    .domain([0, 100])
    .range([H - margin.bottom, margin.top]);

  const svg = d3.select(container).append('svg')
    .attr('width', W).attr('height', H);

  // Grid lines
  svg.selectAll('.grid-line')
    .data([20, 40, 60, 80])
    .enter().append('line')
    .attr('x1', margin.left).attr('x2', W - margin.right)
    .attr('y1', d => y(d)).attr('y2', d => y(d))
    .attr('stroke', 'rgba(255,255,255,0.03)');

  // Y axis labels
  [0, 25, 50, 75, 100].forEach(v => {
    svg.append('text')
      .attr('x', margin.left - 8).attr('y', y(v) + 3)
      .attr('text-anchor', 'end')
      .attr('fill', '#32324a').attr('font-size', '8px').attr('font-family', 'Courier New')
      .text(v + '%');
  });

  // X axis
  svg.append('g')
    .attr('transform', `translate(0,${H - margin.bottom})`)
    .call(d3.axisBottom(x).ticks(5).tickFormat(d3.timeFormat('%m/%d')))
    .selectAll('text').attr('fill', '#52526a').attr('font-size', '8px').attr('font-family', 'Courier New');
  svg.selectAll('.domain, .tick line').attr('stroke', '#1a1a28');

  // Area under curve
  const area = d3.area()
    .x(d => x(d.date)).y0(H - margin.bottom).y1(d => y(d.prob))
    .curve(d3.curveMonotoneX);

  svg.append('path')
    .datum(data)
    .attr('d', area)
    .attr('fill', 'rgba(255,34,51,0.08)');

  // Line
  const line = d3.line()
    .x(d => x(d.date)).y(d => y(d.prob))
    .curve(d3.curveMonotoneX);

  svg.append('path')
    .datum(data)
    .attr('d', line)
    .attr('fill', 'none')
    .attr('stroke', '#ff2233')
    .attr('stroke-width', 2)
    .attr('filter', 'drop-shadow(0 0 4px rgba(255,34,51,0.4))');

  // Dots
  svg.selectAll('.prob-dot')
    .data(data).enter()
    .append('circle')
    .attr('cx', d => x(d.date)).attr('cy', d => y(d.prob))
    .attr('r', 4)
    .attr('fill', '#ff2233')
    .attr('stroke', '#0a0a12')
    .attr('stroke-width', 2)
    .append('title')
    .text(d => `${d.date.toLocaleDateString()} — ${d.prob}%${d.baseRate ? ` (基准率${d.baseRate}%)` : ''}\n${d.reasoning.substring(0, 80)}`);

  // Current probability label
  const last = data[data.length - 1];
  svg.append('text')
    .attr('x', x(last.date) + 8).attr('y', y(last.prob) + 4)
    .attr('fill', '#ff2233').attr('font-size', '14px').attr('font-weight', '600')
    .attr('font-family', 'Courier New')
    .text(last.prob + '%');

  // Base rate reference line (if available)
  const latestBaseRate = data.slice().reverse().find(d => d.baseRate !== null);
  if (latestBaseRate) {
    const br = latestBaseRate.baseRate;
    svg.append('line')
      .attr('x1', margin.left).attr('x2', W - margin.right)
      .attr('y1', y(br)).attr('y2', y(br))
      .attr('stroke', 'rgba(68,136,255,0.4)').attr('stroke-dasharray', '6,3');
    svg.append('text')
      .attr('x', margin.left + 4).attr('y', y(br) - 4)
      .attr('fill', '#4488ff').attr('font-size', '7px').attr('font-family', 'Courier New')
      .text(`BASE ${br}%`);
  }

  // Threshold line at 60%
  svg.append('line')
    .attr('x1', margin.left).attr('x2', W - margin.right)
    .attr('y1', y(60)).attr('y2', y(60))
    .attr('stroke', 'rgba(255,136,0,0.3)').attr('stroke-dasharray', '4,4');
  svg.append('text')
    .attr('x', W - margin.right + 4).attr('y', y(60) + 3)
    .attr('fill', '#ff8800').attr('font-size', '7px').attr('font-family', 'Courier New')
    .text('ALERT');
}

// ═══════════════════════════════════════
// Signals list
// ═══════════════════════════════════════

function renderSignals(signals) {
  const list = document.getElementById('signal-list');
  const L = T_LANG[tLang];

  if (!signals || signals.length === 0) {
    list.innerHTML = `<div class="timeline-empty">${L.noSignals}</div>`;
    return;
  }

  // Show newest first, max 20
  const recent = signals.slice(-20).reverse();
  list.innerHTML = recent.map(s => `
    <div class="signal-item">
      <div class="signal-title">${s.title || '—'}</div>
      <div class="signal-summary">${s.summary || ''}</div>
      <div class="signal-meta">
        ${(s.discovered_at || '').substring(0, 16)}
        ${s.source_url ? `· <a href="${s.source_url}" target="_blank" class="signal-link">source</a>` : ''}
        ${s.relevance ? `· relevance ${Math.round(s.relevance * 100)}%` : ''}
      </div>
    </div>
  `).join('');
}


// ═══════════════════════════════════════
// Related Analyses (from agent/research page)
// ═══════════════════════════════════════

function renderRelatedAnalyses(analyses) {
  const container = document.getElementById('related-analyses');
  if (!analyses || analyses.length === 0) {
    container.innerHTML = '<div class="timeline-empty">暂无相关研判记录</div>';
    return;
  }

  container.innerHTML = analyses.map(a => {
    const report = a.report || {};
    const summary = report.summary || report.current_stage || '—';
    const date = (a.analyzed_at || '').substring(0, 16);
    return `
      <div class="related-item">
        <div class="related-header">
          <span class="related-date">${date}</span>
          <span class="related-model">${a.model_used || '?'}</span>
          <span class="related-depth">${a.depth || 'fast'}</span>
        </div>
        <div class="related-query">${a.query || '—'}</div>
        <div class="related-summary">${(typeof summary === 'string' ? summary : '').substring(0, 120)}${summary.length > 120 ? '...' : ''}</div>
      </div>
    `;
  }).join('');
}


// ═══════════════════════════════════════
// Evolution Panel (accuracy trend + adjustment log)
// ═══════════════════════════════════════

function renderEvolution(evolution, predictions) {
  const accContainer = document.getElementById('evolution-accuracy');
  const logContainer = document.getElementById('evolution-log');

  // Accuracy trend from reviewed predictions
  const reviewed = predictions.filter(p => p.status === 'reviewed' && p.accuracy >= 0);

  if (reviewed.length === 0) {
    accContainer.innerHTML = '<div class="timeline-empty">暂无回溯数据</div>';
  } else {
    // Calculate rolling accuracy
    let cumHits = 0;
    const accData = reviewed.reverse().map((p, i) => {
      if (p.accuracy >= 0.6) cumHits++;
      return {
        index: i + 1,
        accuracy: Math.round((cumHits / (i + 1)) * 100),
        date: new Date(p.predicted_at),
      };
    });

    const W = accContainer.clientWidth || 400;
    const H = 120;
    const margin = { top: 15, right: 20, bottom: 25, left: 35 };

    accContainer.innerHTML = '';
    const svg = d3.select(accContainer).append('svg').attr('width', W).attr('height', H);

    const x = d3.scaleLinear().domain([1, accData.length]).range([margin.left, W - margin.right]);
    const y = d3.scaleLinear().domain([0, 100]).range([H - margin.bottom, margin.top]);

    // Grid
    [25, 50, 75].forEach(v => {
      svg.append('line').attr('x1', margin.left).attr('x2', W - margin.right)
        .attr('y1', y(v)).attr('y2', y(v)).attr('stroke', 'rgba(255,255,255,0.03)');
    });

    // Line
    const line = d3.line().x(d => x(d.index)).y(d => y(d.accuracy)).curve(d3.curveMonotoneX);
    svg.append('path').datum(accData).attr('d', line)
      .attr('fill', 'none').attr('stroke', '#22cc66').attr('stroke-width', 2);

    // Dots
    svg.selectAll('.evo-dot').data(accData).enter().append('circle')
      .attr('cx', d => x(d.index)).attr('cy', d => y(d.accuracy))
      .attr('r', 3).attr('fill', '#22cc66');

    // Labels
    if (accData.length > 0) {
      const last = accData[accData.length - 1];
      svg.append('text').attr('x', x(last.index) + 6).attr('y', y(last.accuracy) + 3)
        .attr('fill', '#22cc66').attr('font-size', '11px').attr('font-weight', '600')
        .attr('font-family', 'Courier New').text(last.accuracy + '%');
    }

    // X axis label
    svg.append('text').attr('x', W / 2).attr('y', H - 3)
      .attr('text-anchor', 'middle').attr('fill', '#32324a')
      .attr('font-size', '8px').attr('font-family', 'Courier New').text('预测次数');
  }

  // Evolution log
  if (evolution.length === 0) {
    logContainer.innerHTML = '<div class="timeline-empty">暂无调整记录</div>';
  } else {
    logContainer.innerHTML = evolution.map(e => `
      <div class="evo-item">
        <div class="evo-item-date">${(e.logged_at || '').substring(0, 16)}</div>
        <div class="evo-item-desc">${e.description || ''}</div>
        ${e.accuracy_after >= 0 ? `<span class="evo-item-acc">${Math.round(e.accuracy_after * 100)}%</span>` : ''}
      </div>
    `).join('');
  }
}


// ═══════════════════════════════════════
// Left panel tab switch + Data Overview
// ═══════════════════════════════════════

function switchTopicsTab(tab) {
  document.querySelectorAll('.tl-tab').forEach(b => b.classList.remove('active'));
  document.querySelector(`.tl-tab[data-tab="${tab}"]`).classList.add('active');
  document.getElementById('tl-pane-topics').style.display = tab === 'topics' ? 'flex' : 'none';
  document.getElementById('tl-pane-data').style.display = tab === 'data' ? 'flex' : 'none';
  document.getElementById('tl-pane-whatif').style.display = tab === 'whatif' ? 'flex' : 'none';
  if (tab === 'data') loadDataOverview();
  if (tab === 'whatif') loadWiModels();
}

async function loadDataOverview() {
  try {
    const res = await fetch(`${API}/topics/data/overview`);
    const d = await res.json();

    // Events
    document.getElementById('do-events').innerHTML = `
      <div class="do-stat-row"><span>总计</span><span class="do-val">${d.events.total}</span></div>
      <div class="do-stat-row"><span>已审核</span><span class="do-val do-green">${d.events.approved}</span></div>
      <div class="do-stat-row"><span>待审核</span><span class="do-val do-orange">${d.events.pending}</span></div>
    `;

    // Quality
    const qTotal = d.quality.high + d.quality.medium + d.quality.low || 1;
    document.getElementById('do-quality').innerHTML = `
      <div class="do-bar-row">
        <span class="do-bar-label">高 (≥80)</span>
        <span class="do-bar-wrap"><span class="do-bar-fill do-bar-green" style="width:${d.quality.high/qTotal*100}%"></span></span>
        <span class="do-bar-num">${d.quality.high}</span>
      </div>
      <div class="do-bar-row">
        <span class="do-bar-label">中 (60-79)</span>
        <span class="do-bar-wrap"><span class="do-bar-fill do-bar-orange" style="width:${d.quality.medium/qTotal*100}%"></span></span>
        <span class="do-bar-num">${d.quality.medium}</span>
      </div>
      <div class="do-bar-row">
        <span class="do-bar-label">低 (<60)</span>
        <span class="do-bar-wrap"><span class="do-bar-fill do-bar-red" style="width:${d.quality.low/qTotal*100}%"></span></span>
        <span class="do-bar-num">${d.quality.low}</span>
      </div>
    `;

    // Sources
    document.getElementById('do-sources').innerHTML = d.sources.map(s => `
      <div class="do-stat-row"><span>${s.source || 'unknown'}</span><span class="do-val">${s.count}</span></div>
    `).join('');

    // Types
    document.getElementById('do-types').innerHTML = d.types.map(t => `
      <div class="do-stat-row"><span>${t.type}</span><span class="do-val">${t.count}</span></div>
    `).join('');

    // Time range
    document.getElementById('do-timerange').innerHTML = `
      <div class="do-stat-row"><span>最早</span><span class="do-val">${(d.time_range.earliest || '—').substring(0,10)}</span></div>
      <div class="do-stat-row"><span>最新</span><span class="do-val">${(d.time_range.latest || '—').substring(0,10)}</span></div>
    `;

    // Counts
    document.getElementById('do-counts').innerHTML = `
      <div class="do-stat-row"><span>分析报告</span><span class="do-val">${d.counts.analyses}</span></div>
      <div class="do-stat-row"><span>信号</span><span class="do-val">${d.counts.signals}</span></div>
      <div class="do-stat-row"><span>推演专题</span><span class="do-val">${d.counts.topics}</span></div>
    `;

    // Recent
    document.getElementById('do-recent').innerHTML = d.recent.map(r => {
      const title = r.title_zh || r.title || '—';
      const qClass = (r.quality || 70) >= 80 ? 'do-green' : (r.quality || 70) >= 60 ? 'do-orange' : 'do-red';
      const statusIcon = r.status === 'approved' ? '✓' : '○';
      return `<div class="do-recent-item">
        <span class="do-recent-status">${statusIcon}</span>
        <span class="do-recent-title">${title.substring(0,20)}</span>
        <span class="do-recent-q ${qClass}">Q${r.quality || '?'}</span>
      </div>`;
    }).join('');

  } catch (e) {
    console.error('Failed to load data overview:', e);
  }
}


// ═══════════════════════════════════════
// Video generation
// ═══════════════════════════════════════

async function generateVideo() {
  if (!currentTopicId) return;

  const modal = document.getElementById('video-modal');
  modal.style.display = 'flex';

  const status = document.getElementById('video-status');
  const progress = document.getElementById('video-progress-bar');
  const preview = document.getElementById('video-preview');
  const actions = document.getElementById('video-actions');

  status.textContent = '正在生成视频...（预计2-3分钟）';
  progress.style.width = '10%';
  preview.innerHTML = '';
  actions.style.display = 'none';

  // Simulate progress
  let pct = 10;
  const progressTimer = setInterval(() => {
    if (pct < 90) {
      pct += Math.random() * 5;
      progress.style.width = Math.min(pct, 90) + '%';
    }
  }, 3000);

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5 * 60 * 1000); // 5 min timeout
    const res = await fetch(`${API}/topics/export/video`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: currentTopicId }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    clearInterval(progressTimer);

    if (!res.ok) {
      const err = await res.text();
      throw new Error(err);
    }

    progress.style.width = '100%';
    status.textContent = '视频生成完成！';

    // Get video blob
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);

    // Show preview
    preview.innerHTML = `<video controls autoplay style="width:100%;max-height:400px;border:1px solid rgba(255,255,255,0.05)">
      <source src="${url}" type="video/mp4">
    </video>`;

    // Show download button
    const dl = document.getElementById('video-download');
    dl.href = url;
    dl.download = `${topicData?.topic?.name || 'prediction'}_video.mp4`;
    actions.style.display = 'flex';

  } catch (e) {
    clearInterval(progressTimer);
    status.textContent = '生成失败: ' + (e.message || 'unknown');
    progress.style.width = '0%';
    console.error('Video generation failed:', e);
  }
}

function closeVideoModal() {
  document.getElementById('video-modal').style.display = 'none';
}


// ═══════════════════════════════════════
// What-If 推演沙盘
// ═══════════════════════════════════════

let _whatIfHistory = [];
let _wiModel = 'deepseek';

async function loadWiModels() {
  try {
    const res = await fetch(`${API}/agent/models`);
    const data = await res.json();
    const available = data.models || [];
    const container = document.getElementById('wi-model-select');
    if (!container) return;
    container.innerHTML = available.map(m => {
      const active = m === _wiModel;
      return `<span class="wi-model-btn ${active ? 'active' : ''}"
                data-model="${m}" onclick="selectWiModel(this)">${TOPIC_MODEL_LABELS[m] || m}</span>`;
    }).join('');
  } catch(e) {}
}

function selectWiModel(el) {
  document.querySelectorAll('.wi-model-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
  _wiModel = el.dataset.model;
}

async function runWhatIf() {
  const input = document.getElementById('wi-condition');
  const condition = input.value.trim();
  if (!condition) return;

  const btn = document.getElementById('wi-run-btn');
  btn.disabled = true;
  btn.textContent = '▶ 推演中...';

  try {
    const res = await fetch(`${API}/topics/whatif`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ condition, topic_id: currentTopicId, model: _wiModel }),
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();

    // Save to history
    _whatIfHistory.unshift({ condition, result: data, time: new Date().toLocaleTimeString() });
    _renderWhatIfHistory();

    // Show result panel
    _renderWhatIfResult(data);

  } catch (e) {
    console.error('What-If failed:', e);
    alert('推演失败: ' + (e.message || 'unknown'));
  }

  btn.disabled = false;
  btn.textContent = '▶ 开始推演';
}

function _renderWhatIfResult(data) {
  // Show result panel, hide topic columns
  document.getElementById('wi-result-panel').style.display = 'block';

  // Header
  document.getElementById('wi-result-condition').innerHTML =
    `<span class="wi-cond-label">假设</span> ${data.condition || ''}` +
    (data.condition_analysis ? `<div class="wi-cond-analysis">${data.condition_analysis}</div>` : '');

  // Direct impacts
  const directList = document.getElementById('wi-direct-list');
  directList.innerHTML = (data.direct_impacts || []).map(d => `
    <div class="wi-impact-row">
      <div class="wi-impact-bar-wrap">
        <div class="wi-impact-bar" style="width:${d.probability}%;background:${_wiProbColor(d.probability)}"></div>
      </div>
      <div class="wi-impact-info">
        <div class="wi-impact-event">${d.event}</div>
        <div class="wi-impact-reasoning">${d.reasoning || ''}</div>
      </div>
      <div class="wi-impact-prob" style="color:${_wiProbColor(d.probability)}">${d.probability}%</div>
    </div>
  `).join('') || '<div class="timeline-empty">—</div>';

  // Cascade impacts
  const cascadeList = document.getElementById('wi-cascade-list');
  cascadeList.innerHTML = (data.cascade_impacts || []).map(d => `
    <div class="wi-impact-row wi-cascade">
      <div class="wi-impact-bar-wrap">
        <div class="wi-impact-bar" style="width:${d.probability}%;background:${_wiProbColor(d.probability)}"></div>
      </div>
      <div class="wi-impact-info">
        <div class="wi-impact-event">${d.event} <span class="wi-layer">L${d.layer || 2}</span></div>
        <div class="wi-impact-reasoning">${d.reasoning || ''}</div>
      </div>
      <div class="wi-impact-prob" style="color:${_wiProbColor(d.probability)}">${d.probability}%</div>
    </div>
  `).join('') || '<div class="timeline-empty">—</div>';

  // Timeline
  const timelineList = document.getElementById('wi-timeline-list');
  timelineList.innerHTML = (data.timeline || []).map(t => `
    <div class="wi-timeline-row">
      <div class="wi-timeline-time">${t.time}</div>
      <div class="wi-timeline-dot"></div>
      <div class="wi-timeline-events">${t.events}</div>
    </div>
  `).join('') || '<div class="timeline-empty">—</div>';

  // Topic probability impacts
  const topicList = document.getElementById('wi-topic-impact-list');
  topicList.innerHTML = (data.topic_impacts || []).map(t => {
    const diff = (t.new_prob || 0) - (t.current_prob || 0);
    const arrow = diff > 0 ? '↑' : diff < 0 ? '↓' : '→';
    const diffClass = diff > 0 ? 'wi-up' : diff < 0 ? 'wi-down' : 'wi-stable';
    return `
      <div class="wi-topic-row">
        <div class="wi-topic-name">${t.topic_name}</div>
        <div class="wi-topic-prob-change">
          <span class="wi-prob-old">${t.current_prob || '?'}%</span>
          <span class="wi-prob-arrow ${diffClass}">${arrow}</span>
          <span class="wi-prob-new ${diffClass}">${t.new_prob || '?'}%</span>
        </div>
        <div class="wi-topic-reasoning">${t.reasoning || ''}</div>
      </div>
    `;
  }).join('') || '<div class="timeline-empty">—</div>';

  // Wildcard
  if (data.wildcard) {
    topicList.innerHTML += `
      <div class="wi-wildcard">
        <span class="wi-wildcard-label">黑天鹅</span>
        ${data.wildcard}
      </div>
    `;
  }
}

function _wiProbColor(prob) {
  if (prob >= 70) return '#ff2233';
  if (prob >= 40) return '#ff8800';
  return '#4488ff';
}

function closeWhatIf() {
  document.getElementById('wi-result-panel').style.display = 'none';
}

function _renderWhatIfHistory() {
  const list = document.getElementById('wi-history-list');
  if (!_whatIfHistory.length) {
    list.innerHTML = '<div class="timeline-empty">暂无推演记录</div>';
    return;
  }
  list.innerHTML = _whatIfHistory.map((h, i) => `
    <div class="wi-history-item" onclick="_replayWhatIf(${i})">
      <div class="wi-history-cond">${h.condition.substring(0, 30)}${h.condition.length > 30 ? '...' : ''}</div>
      <div class="wi-history-time">${h.time}</div>
    </div>
  `).join('');
}

function _replayWhatIf(index) {
  const h = _whatIfHistory[index];
  if (h && h.result) {
    _renderWhatIfResult(h.result);
    switchTopicsTab('topics'); // switch back to main view to see result
  }
}


// ── Go to Intel page with topic keywords pre-filled ──
function gotoIntel() {
  if (!topicData || !topicData.topic) {
    alert('请先选择一个专题');
    return;
  }
  const keywords = topicData.topic.keywords.join(' ');
  const name = topicData.topic.name;
  // Pass keywords + topic id via URL params
  location.href = `agent/index.html?q=${encodeURIComponent(keywords)}&topic_id=${topicData.topic.id}&topic_name=${encodeURIComponent(name)}`;
}

// ── Init ──
applyTopicLang();
loadTopics().then(() => {
  // Auto-open topic from URL param (e.g. topics.html?id=3)
  const params = new URLSearchParams(location.search);
  const id = params.get('id');
  if (id) selectTopic(parseInt(id));
});
