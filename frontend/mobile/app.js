// ════════════════════════════════════════
// Mobile App — 峥嵘空间智能决策系统
// ════════════════════════════════════════

let currentPage = 'map';
let mTopicId = null;
let mModel = 'deepseek';
let mDepth = 'fast';
let mMap = null;
let mSelectedEvents = [];

// ── Page switching ──
function switchPage(page) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.getElementById('page-' + page).classList.add('active');
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.page === page));
  currentPage = page;

  if (page === 'map' && !mMap) initMap();
  if (page === 'wargame') loadMTopics();
  if (page === 'me') loadMSystem();
}

// ════════════════════════════════════════
// MAP PAGE
// ════════════════════════════════════════

function initMap() {
  mMap = L.map('map-container', { zoomControl: false, attributionControl: false }).setView([32, 50], 4);
  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '',
    maxZoom: 18,
  }).addTo(mMap);

  // Load events
  fetch(`${API}/events`).then(r => r.json()).then(events => {
    document.getElementById('event-count').textContent = events.length;
    events.forEach(ev => {
      if (!ev.latitude || !ev.longitude) return;
      const color = ev.risk_level === 'high' ? '#ff2233' : ev.risk_level === 'medium' ? '#ff8800' : '#52526a';
      L.circleMarker([ev.latitude, ev.longitude], {
        radius: 6, fillColor: color, fillOpacity: 0.7, stroke: false,
      }).addTo(mMap).on('click', () => {
        const info = document.getElementById('map-info');
        info.style.display = 'block';
        document.getElementById('map-info-title').textContent = ev.title_zh || ev.title;
        document.getElementById('map-info-body').innerHTML =
          `<div>${ev.summary_zh || ev.summary || ''}</div>
           <div style="margin-top:6px;color:var(--dim);font-size:10px">${ev.date_time || ''} · ${ev.country || ''}</div>`;
      });
    });
  }).catch(() => {});

  // Close info on map click
  mMap.on('click', () => {
    document.getElementById('map-info').style.display = 'none';
  });
}

// ════════════════════════════════════════
// INTEL PAGE
// ════════════════════════════════════════

async function mSearch() {
  const query = document.getElementById('m-search-input').value.trim();
  if (!query) return;

  const btn = document.getElementById('m-search-btn');
  const status = document.getElementById('m-search-status');
  btn.disabled = true;
  status.textContent = '检索中...';

  try {
    const res = await fetch(`${API}/agent/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, max_results: 8 }),
    });
    const data = await res.json();
    status.textContent = `找到 ${data.event_count} 个事件`;

    mSelectedEvents = data.events || [];
    const container = document.getElementById('m-events');
    container.innerHTML = mSelectedEvents.map((ev, i) => `
      <div class="card" style="padding:10px">
        <div style="font-size:12px;color:var(--bright)">${ev.title_zh || ev.title}</div>
        <div style="font-size:10px;color:var(--dim);margin-top:4px">${ev.date_time || ''} · ${ev.country || ''}</div>
      </div>
    `).join('') || '<div class="status-text">未找到事件</div>';

    // Show analyze section
    if (mSelectedEvents.length > 0) {
      document.getElementById('m-analyze-section').style.display = 'block';
      loadMModels();
    }
  } catch (e) {
    status.textContent = '检索失败: ' + (e.message || '');
  }
  btn.disabled = false;
}

async function loadMModels() {
  try {
    const res = await fetch(`${API}/agent/models`);
    const data = await res.json();
    const container = document.getElementById('m-model-select');
    container.innerHTML = (data.models || []).map(m => {
      const labels = { kimi: 'Kimi', deepseek: 'DeepSeek', gpt: 'GPT-4o', claude: 'Claude', gemini: 'Gemini' };
      const active = m === mModel ? 'active' : '';
      return `<span class="m-chip ${active}" data-model="${m}" onclick="mSelectModel(this)">${labels[m] || m}</span>`;
    }).join('');
  } catch (e) {}
}

function mSelectModel(el) {
  document.querySelectorAll('#m-model-select .m-chip').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  mModel = el.dataset.model;
}

function mSelectDepth(el) {
  document.querySelectorAll('#m-depth-select .m-chip').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  mDepth = el.dataset.depth;
}

async function mAnalyze() {
  if (!mSelectedEvents.length) return;

  const btn = document.getElementById('m-analyze-btn');
  const reportDiv = document.getElementById('m-report');
  btn.disabled = true;
  btn.textContent = '分析中...';
  reportDiv.style.display = 'block';
  reportDiv.innerHTML = '<div class="loading">正在分析</div>';

  try {
    const res = await fetch(`${API}/agent/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        events: mSelectedEvents,
        model: mModel,
        depth: mDepth,
        mode: 'roleplay',
        question: document.getElementById('m-search-input').value.trim(),
      }),
    });
    const data = await res.json();
    const report = data.report || {};

    reportDiv.innerHTML = `
      <div class="report-section">
        <div class="report-label">核心判断</div>
        <div class="report-text">${report.summary || '—'}</div>
      </div>
      ${report.executive_summary ? `
      <div class="report-section">
        <div class="report-label">执行摘要</div>
        <div class="report-text">${report.executive_summary}</div>
      </div>` : ''}
      ${(report.scenarios || []).length > 0 ? `
      <div class="report-section">
        <div class="report-label">情景预测</div>
        ${report.scenarios.map(s => `
          <div class="scenario-row">
            <span class="scenario-name">${s.name || ''}</span>
            <span class="scenario-prob">${s.probability || 0}%</span>
          </div>
        `).join('')}
      </div>` : ''}
      ${report.most_likely ? `
      <div class="report-section">
        <div class="report-label">最可能发生</div>
        <div class="report-text">${report.most_likely}</div>
      </div>` : ''}
      ${(report.recommendations || []).length > 0 ? `
      <div class="report-section">
        <div class="report-label">行动建议</div>
        ${report.recommendations.map(r => `<div class="report-text" style="margin-bottom:4px">· ${r}</div>`).join('')}
      </div>` : ''}
    `;
  } catch (e) {
    reportDiv.innerHTML = `<div class="status-text" style="color:var(--red)">分析失败: ${e.message || ''}</div>`;
  }

  btn.disabled = false;
  btn.textContent = '▶ 开始分析';
}

// ════════════════════════════════════════
// WARGAME PAGE
// ════════════════════════════════════════

async function loadMTopics() {
  try {
    const res = await fetch(`${API}/topics`);
    const topics = await res.json();
    const list = document.getElementById('m-topic-list');

    if (!mTopicId) {
      document.getElementById('m-topic-detail').style.display = 'none';
      list.style.display = 'flex';
    }

    list.innerHTML = topics.map(t => {
      const riskClass = t.prediction_count > 2 ? 'risk-active' : t.event_count > 10 ? 'risk-watch' : '';
      return `
        <div class="topic-card ${riskClass}" onclick="selectMTopic(${t.id})">
          <div class="topic-card-name">${t.name}</div>
          <div class="topic-card-stats">${t.event_count} 事件 · ${t.prediction_count} 次预测</div>
          <div class="topic-card-kw">${t.keywords.slice(0, 3).join(' · ')}</div>
        </div>
      `;
    }).join('') || '<div class="status-text">暂无专题</div>';
  } catch (e) {}
}

async function selectMTopic(id) {
  mTopicId = id;
  document.getElementById('m-topic-list').style.display = 'none';
  document.getElementById('m-topic-detail').style.display = 'block';

  try {
    const res = await fetch(`${API}/topics/${id}`);
    const data = await res.json();

    document.getElementById('m-topic-name').textContent = data.topic.name;

    // Probability
    const hist = data.probability_history || [];
    if (hist.length > 0) {
      const latest = hist[hist.length - 1];
      document.getElementById('m-topic-prob').textContent = latest.probability + '%';
      if (hist.length > 1) {
        const prev = hist[hist.length - 2].probability;
        const diff = latest.probability - prev;
        const arrow = diff > 0 ? '↑' : diff < 0 ? '↓' : '→';
        document.getElementById('m-topic-direction').textContent = `${arrow} ${diff > 0 ? '+' : ''}${diff}%`;
      }
    } else {
      document.getElementById('m-topic-prob').textContent = '—';
      document.getElementById('m-topic-direction').textContent = '';
    }

    // Signals
    const signals = data.signals || [];
    const signalDiv = document.getElementById('m-signals');
    signalDiv.innerHTML = `<div class="card-label">最新信号 (${signals.length})</div>` +
      signals.slice(-5).reverse().map(s => `
        <div class="signal-item">
          <div class="signal-title">${s.title || '—'}</div>
          <div class="signal-meta">${(s.discovered_at || '').substring(0, 16)}</div>
        </div>
      `).join('') || '<div class="status-text">暂无信号</div>';

    // Predictions
    const preds = data.predictions || [];
    const predDiv = document.getElementById('m-predictions');
    predDiv.innerHTML = preds.slice(0, 5).map(p => {
      let report = p.report || {};
      if (typeof report === 'string') try { report = JSON.parse(report); } catch { report = {}; }
      const isReviewed = p.status === 'reviewed';
      const acc = p.accuracy >= 0 ? Math.round(p.accuracy * 100) : null;
      const tag = isReviewed
        ? (acc >= 60 ? `<span class="pred-tag pred-hit">命中 ${acc}%</span>` : `<span class="pred-tag pred-miss">未命中 ${acc}%</span>`)
        : `<span class="pred-tag pred-pending">待验证</span>`;
      const summary = report.summary || report.executive_summary || '—';
      return `
        <div class="pred-card">
          <div class="pred-header">
            <span class="pred-date">${(p.predicted_at || '').substring(0, 16)}</span>
            <span class="pred-model">${p.model_used || '?'}</span>
            ${tag}
          </div>
          <div class="pred-summary">${typeof summary === 'string' ? summary.substring(0, 100) : '—'}...</div>
        </div>
      `;
    }).join('') || '<div class="status-text">暂无预测</div>';

  } catch (e) {}
}

async function mScan() {
  if (!mTopicId) return;
  const btns = document.querySelectorAll('.card-actions .m-btn');
  btns.forEach(b => b.disabled = true);

  try {
    await fetch(`${API}/topics/monitor/scan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: mTopicId }),
    });
    await selectMTopic(mTopicId);
  } catch (e) {}

  btns.forEach(b => b.disabled = false);
}

async function mPredict() {
  if (!mTopicId) return;
  const btns = document.querySelectorAll('.card-actions .m-btn');
  btns.forEach(b => b.disabled = true);

  try {
    await fetch(`${API}/topics/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: mTopicId, model: 'deepseek', depth: 'fast' }),
    });
    await selectMTopic(mTopicId);
  } catch (e) {}

  btns.forEach(b => b.disabled = false);
}

async function mWhatIf() {
  if (!mTopicId) return;
  const condition = prompt('输入假设条件：\n例：如果伊朗封锁霍尔木兹海峡');
  if (!condition) return;

  const detail = document.getElementById('m-topic-detail');
  detail.insertAdjacentHTML('beforeend', '<div class="card loading" id="m-whatif-loading">推演中</div>');

  try {
    const res = await fetch(`${API}/topics/whatif`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ condition, topic_id: mTopicId, model: 'deepseek' }),
    });
    const data = await res.json();

    const el = document.getElementById('m-whatif-loading');
    el.classList.remove('loading');
    el.innerHTML = `
      <div class="card-label">What-If 推演</div>
      <div style="font-size:12px;color:var(--bright);margin-bottom:8px">${condition}</div>
      <div class="report-label" style="margin-top:10px">直接影响</div>
      ${(data.direct_impacts || []).map(d =>
        `<div style="font-size:11px;margin-bottom:6px"><span style="color:var(--red)">${d.probability}%</span> ${d.event}</div>`
      ).join('')}
      <div class="report-label" style="margin-top:10px">时间线</div>
      ${(data.timeline || []).map(t =>
        `<div style="font-size:11px;margin-bottom:4px"><span style="color:var(--red)">${t.time}</span> ${t.events}</div>`
      ).join('')}
    `;
  } catch (e) {
    document.getElementById('m-whatif-loading').innerHTML = `<div style="color:var(--red)">推演失败</div>`;
  }
}

// ════════════════════════════════════════
// SYSTEM PAGE
// ════════════════════════════════════════

async function loadMSystem() {
  try {
    const [overviewRes, scoresRes, topicsRes] = await Promise.all([
      fetch(`${API}/topics/data/overview`),
      fetch(`${API}/topics/scores/all`),
      fetch(`${API}/topics`),
    ]);
    const overview = await overviewRes.json();
    const scores = await scoresRes.json();
    const topics = await topicsRes.json();

    // Data overview
    document.getElementById('m-data-overview').innerHTML = `
      <div class="info-row"><span>事件总数</span><span>${overview.events.total}</span></div>
      <div class="info-row"><span>已审核</span><span style="color:var(--green)">${overview.events.approved}</span></div>
      <div class="info-row"><span>待审核</span><span style="color:var(--orange)">${overview.events.pending}</span></div>
      <div class="info-row"><span>信号数</span><span>${overview.counts.signals}</span></div>
      <div class="info-row"><span>分析报告</span><span>${overview.counts.analyses}</span></div>
    `;

    // Counts
    document.getElementById('m-topic-count').textContent = topics.length;
    document.getElementById('m-event-total').textContent = overview.events.total;

    const predRes = await fetch(`${API}/topics`);
    const allTopics = await predRes.json();
    const totalPreds = allTopics.reduce((s, t) => s + t.prediction_count, 0);
    document.getElementById('m-pred-count').textContent = totalPreds;

    // Model scores
    document.getElementById('m-model-scores').innerHTML = scores.length > 0 ? scores.map(s => `
      <div class="score-row">
        <span class="score-model">${s.model_used}</span>
        <div class="score-bar"><div class="score-bar-fill" style="width:${Math.round(s.avg_accuracy * 100)}%"></div></div>
        <span class="score-pct">${Math.round(s.avg_accuracy * 100)}%</span>
      </div>
    `).join('') : '<div class="status-text">暂无数据</div>';

  } catch (e) {}
}

// ── Init ──
switchPage('map');
