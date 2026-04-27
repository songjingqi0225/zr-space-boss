// API 由 config.js 提供

const LANG = {
  en: {
    eventsLog: 'EVENTS',
    pending: 'PENDING',
    situation: '▶ SITUATION STATUS',
    overview: 'OVERVIEW',
    topNodes: 'TOP NODES',
    watchPoints: 'WATCH POINTS',
    eventDetail: '▶ EVENT DETAIL',
    selectEvent: '— SELECT AN EVENT —',
    date: 'DATE',
    location: 'LOCATION',
    type: 'TYPE',
    target: 'TARGET',
    risk: 'RISK',
    source: 'SOURCE',
    btnLabel: '中文',
    // Buttons
    play: '▶ PLAY',
    pause: '|| PAUSE',
    replay: '↺ REPLAY',
    exportMap: '↓ EXPORT',
    refresh: '↻ REFRESH',
    approveAll: '✓ APPROVE ALL',
    fetchNew: '↻ FETCH NEW',
    approve: '✓ APPROVE',
    reject: '✕ DELETE',
    preview: 'PREVIEW',
    // Layer buttons
    dark: 'DARK',
    sat: 'SAT',
    topo: 'TOPO',
    heat: 'HEAT',
    graph: 'GRAPH',
    // Search
    searchPlaceholder: 'SEARCH LOCATION...',
    noResults: 'NO RESULTS',
    // Pending
    noPending: '— NO PENDING EVENTS —',
    similar: 'SIMILAR',
    noGps: 'NO GPS',
    // Graph modal
    graphTitle: '▶ ACTOR RELATIONSHIP GRAPH',
    attack: 'ATTACK',
    naval: 'NAVAL',
    diplomatic: 'DIPLOMATIC',
    other: 'OTHER',
  },
  zh: {
    eventsLog: '事件',
    pending: '待审',
    situation: '▶ 态势状态',
    overview: '总览',
    topNodes: '重点节点',
    watchPoints: '关注要点',
    eventDetail: '▶ 事件详情',
    selectEvent: '— 请选择一个事件 —',
    date: '日期',
    location: '位置',
    type: '类型',
    target: '目标',
    risk: '风险',
    source: '来源',
    btnLabel: 'English',
    // Buttons
    play: '▶ 播放',
    pause: '|| 暂停',
    replay: '↺ 重播',
    exportMap: '↓ 导出',
    refresh: '↻ 刷新',
    approveAll: '✓ 全部批准',
    fetchNew: '↻ 抓取新事件',
    approve: '✓ 批准',
    reject: '✕ 删除',
    preview: '预览',
    // Layer buttons
    dark: '暗色',
    sat: '卫星',
    topo: '地形',
    heat: '热力',
    graph: '图谱',
    // Search
    searchPlaceholder: '搜索地点...',
    noResults: '未找到结果',
    // Pending
    noPending: '— 无待审核事件 —',
    similar: '疑似重复',
    noGps: '无坐标',
    // Graph modal
    graphTitle: '▶ 行为体关系图谱',
    attack: '攻击',
    naval: '海上',
    diplomatic: '外交',
    other: '其他',
  }
};

let currentLang = localStorage.getItem('spatial_lang') || 'zh';
let currentEvent = null;
let summaryData = null;
let allEvents = [];

// 播放状态
let playbackIndex = -1;
let isPlaying = false;
let playTimer = null;
const PLAY_INTERVAL = 1200;

let markers = {};
let arrowLayers = [];

// 切换语言
function toggleLang() {
  currentLang = currentLang === 'en' ? 'zh' : 'en';
  localStorage.setItem('spatial_lang', currentLang);
  applyLang();
  renderEventList();
  if (summaryData) renderSummary();
  if (currentEvent) showDetail(currentEvent);
  renderPendingList();
  if (window._updateNavLang) window._updateNavLang(currentLang);
}

// 应用界面语言
function applyLang() {
  const L = LANG[currentLang];
  // Left panel tabs
  document.getElementById('label-events').textContent = L.eventsLog;
  const pendingTab = document.querySelector('.left-tab[data-tab="pending"]');
  if (pendingTab) {
    const badge = document.getElementById('pending-badge');
    const badgeHTML = badge ? badge.outerHTML : '';
    pendingTab.innerHTML = L.pending + ' ' + badgeHTML;
  }
  // Right panel
  document.getElementById('label-situation').textContent = L.situation;
  document.getElementById('label-overview').textContent = L.overview;
  document.getElementById('label-nodes').textContent = L.topNodes;
  document.getElementById('label-watch').textContent = L.watchPoints;
  document.getElementById('label-detail').textContent = L.eventDetail;
  // Lang button
  document.getElementById('lang-btn').textContent = L.btnLabel;
  // Playback bar buttons
  const playBtn = document.getElementById('play-btn');
  if (playBtn && !isPlaying) playBtn.textContent = L.play;
  document.getElementById('export-btn').textContent = L.exportMap;
  const refreshBtn = document.getElementById('refresh-btn');
  if (refreshBtn && !refreshBtn.disabled) refreshBtn.textContent = L.refresh;
  // Pending actions
  const approveAllBtn = document.getElementById('approve-all-btn');
  if (approveAllBtn) approveAllBtn.textContent = L.approveAll;
  const fetchBtn = document.getElementById('refresh-pending-btn');
  if (fetchBtn) fetchBtn.textContent = L.fetchNew;
  // Layer buttons
  document.querySelectorAll('.layer-btn[data-layer="dark"]').forEach(b => b.textContent = L.dark);
  document.querySelectorAll('.layer-btn[data-layer="satellite"]').forEach(b => b.textContent = L.sat);
  document.querySelectorAll('.layer-btn[data-layer="terrain"]').forEach(b => b.textContent = L.topo);
  const heatBtn = document.getElementById('heat-btn');
  if (heatBtn) heatBtn.textContent = L.heat;
  document.querySelectorAll('.graph-btn').forEach(b => b.textContent = L.graph);
  // Search
  document.getElementById('search-input').placeholder = L.searchPlaceholder;
  // Graph modal
  const graphHeader = document.querySelector('#graph-header > span:first-child');
  if (graphHeader) graphHeader.textContent = L.graphTitle;
  const legendItems = document.querySelectorAll('#graph-legend .legend-item');
  const legendKeys = ['attack', 'naval', 'diplomatic', 'other'];
  legendItems.forEach((el, i) => {
    if (legendKeys[i]) {
      const line = el.querySelector('.legend-line');
      el.textContent = '';
      if (line) el.appendChild(line);
      el.appendChild(document.createTextNode(L[legendKeys[i]]));
    }
  });
  // Event detail empty state
  if (!currentEvent) {
    document.getElementById('event-detail').innerHTML =
      `<div class="no-select">${L.selectEvent}</div>`;
  }
}

// 顶部时钟
function updateClock() {
  const now = new Date();
  document.getElementById('top-time').textContent =
    now.toISOString().replace('T', ' ').substring(0, 19) + ' UTC';
}
setInterval(updateClock, 1000);
updateClock();

// 初始化地图
const map = L.map('map', {
  center: [29, 45],
  zoom: 5,
  zoomControl: false,
  attributionControl: false
});
L.control.zoom({ position: 'topright' }).addTo(map);

// 图层配置
const LAYERS = {
  dark: {
    url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
  },
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
  },
  terrain: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}'
  }
};

let currentTileLayer = null;
let hillshadeLayer = null;

function switchLayer(type) {
  if (currentTileLayer) map.removeLayer(currentTileLayer);
  if (hillshadeLayer) { map.removeLayer(hillshadeLayer); hillshadeLayer = null; }

  const cfg = LAYERS[type];
  currentTileLayer = L.tileLayer(cfg.url, { crossOrigin: 'anonymous' }).addTo(map);
  currentTileLayer.bringToBack();

  if (cfg.hillshade) {
    hillshadeLayer = L.tileLayer(cfg.hillshade, { opacity: 0.45 }).addTo(map);
    hillshadeLayer.bringToBack();
    currentTileLayer.bringToBack();
  }

  document.body.className = `layer-${type}`;
  document.querySelectorAll('.layer-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.layer === type);
  });
}

switchLayer('dark');

// 受袭国家边界高亮
const AFFECTED_COUNTRIES = [
  { code: 'IRN', color: '#ff2222', opacity: 0.18 },  // 伊朗：最多事件
  { code: 'ISR', color: '#ff4400', opacity: 0.15 },  // 以色列
  { code: 'ARE', color: '#ff8800', opacity: 0.12 },  // 阿联酋
  { code: 'KWT', color: '#ff8800', opacity: 0.12 },  // 科威特
  { code: 'IRQ', color: '#ff8800', opacity: 0.12 },  // 伊拉克
  { code: 'QAT', color: '#ff8800', opacity: 0.10 },  // 卡塔尔
  { code: 'JOR', color: '#ff8800', opacity: 0.10 },  // 约旦
  { code: 'LKA', color: '#888888', opacity: 0.10 },  // 斯里兰卡
];

async function loadCountryHighlights() {
  const base = 'https://raw.githubusercontent.com/johan/world.geo.json/master/countries';
  await Promise.all(AFFECTED_COUNTRIES.map(async ({ code, color, opacity }) => {
    try {
      const res = await fetch(`${base}/${code}.geo.json`);
      const geojson = await res.json();
      L.geoJSON(geojson, {
        style: {
          color: color,
          weight: 1,
          fillColor: color,
          fillOpacity: opacity,
          opacity: 0.4
        },
        interactive: false
      }).addTo(map);
    } catch (e) {
      console.warn(`Failed to load country: ${code}`);
    }
  }));
}

loadCountryHighlights();

function getRiskColor(level) {
  if (level === 'high') return '#ff2222';
  if (level === 'medium') return '#ff8800';
  return '#888888';
}

function makeMarker(event) {
  const color = getRiskColor(event.risk_level);
  const icon = L.divIcon({
    className: '',
    html: `<div style="
      width:10px;height:10px;
      background:${color};
      box-shadow:0 0 8px ${color};
      border:1px solid #333333;
    "></div>`,
    iconSize: [10, 10],
    iconAnchor: [5, 5]
  });
  return icon;
}

// --- 箭头绘制 ---
function getBearing(lat1, lon1, lat2, lon2) {
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const lat1R = lat1 * Math.PI / 180;
  const lat2R = lat2 * Math.PI / 180;
  const y = Math.sin(dLon) * Math.cos(lat2R);
  const x = Math.cos(lat1R) * Math.sin(lat2R) - Math.sin(lat1R) * Math.cos(lat2R) * Math.cos(dLon);
  return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
}

function drawArrow(fromEvent, toEvent) {
  const from = [fromEvent.latitude, fromEvent.longitude];
  const to = [toEvent.latitude, toEvent.longitude];

  const line = L.polyline([from, to], {
    color: '#888888',
    weight: 1.5,
    opacity: 0.6,
    dashArray: '5, 8'
  }).addTo(map);

  const bearing = getBearing(from[0], from[1], to[0], to[1]);
  const arrowIcon = L.divIcon({
    className: '',
    html: `<svg width="14" height="14" viewBox="0 0 14 14"
      style="transform:rotate(${bearing - 90}deg);transform-origin:7px 7px;display:block;">
      <polygon points="7,1 13,13 7,10 1,13" fill="#aaaaaa" opacity="0.8"/>
    </svg>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7]
  });

  const arrowHead = L.marker(to, { icon: arrowIcon, interactive: false }).addTo(map);
  arrowLayers.push(line, arrowHead);
}

// --- 标记管理 ---
function addEventMarker(event) {
  if (markers[event.id]) return;
  const marker = L.marker([event.latitude, event.longitude], {
    icon: makeMarker(event)
  }).addTo(map);

  const title = currentLang === 'zh' && event.title_zh ? event.title_zh : event.title;
  marker.bindPopup(`
    <div style="font-family:monospace;font-size:11px;color:#cccccc;background:#0f0f0f;padding:6px;border:1px solid #333">
      <b>${title}</b><br>
      <span style="color:#555">${event.city}, ${event.country}</span>
    </div>
  `);
  markers[event.id] = marker;
}

// --- 播放控制 ---
function togglePlay() {
  if (isPlaying) {
    pause();
  } else {
    if (playbackIndex >= allEvents.length - 1) resetPlayback();
    play();
  }
}

function play() {
  isPlaying = true;
  document.getElementById('play-btn').textContent = '|| PAUSE';
  playTimer = setInterval(() => {
    const next = playbackIndex + 1;
    if (next >= allEvents.length) {
      pause();
      document.getElementById('play-btn').textContent = '↺ REPLAY';
      return;
    }
    stepTo(next);
  }, PLAY_INTERVAL);
}

function pause() {
  isPlaying = false;
  document.getElementById('play-btn').textContent = '▶ PLAY';
  clearInterval(playTimer);
  playTimer = null;
}

function resetPlayback() {
  Object.values(markers).forEach(m => map.removeLayer(m));
  markers = {};
  arrowLayers.forEach(l => map.removeLayer(l));
  arrowLayers = [];
  playbackIndex = -1;
  updatePlaybackUI();
}

function stepTo(index) {
  if (index < 0 || index >= allEvents.length) return;
  const event = allEvents[index];

  addEventMarker(event);

  if (index > 0 && playbackIndex === index - 1) {
    drawArrow(allEvents[index - 1], event);
  }

  playbackIndex = index;
  currentEvent = event;
  updatePlaybackUI();
  syncLeftPanel(index);
  map.panTo([event.latitude, event.longitude], { animate: true, duration: 0.5 });
  showDetail(event);
}

function jumpTo(index) {
  if (index < 0 || index >= allEvents.length) return;
  const wasPlaying = isPlaying;
  if (isPlaying) pause();

  if (index < playbackIndex) {
    // 往前跳：重置后重建
    resetPlayback();
    for (let i = 0; i <= index; i++) {
      addEventMarker(allEvents[i]);
      if (i > 0) drawArrow(allEvents[i - 1], allEvents[i]);
    }
  } else {
    // 往后跳：补齐中间事件
    for (let i = playbackIndex + 1; i <= index; i++) {
      addEventMarker(allEvents[i]);
      if (i > 0) drawArrow(allEvents[i - 1], allEvents[i]);
    }
  }

  playbackIndex = index;
  currentEvent = allEvents[index];
  updatePlaybackUI();
  syncLeftPanel(index);
  map.panTo([allEvents[index].latitude, allEvents[index].longitude]);
  showDetail(allEvents[index]);

  if (wasPlaying) play();
}

function updatePlaybackUI() {
  const bar = document.getElementById('progress-bar');
  if (!bar) return;
  bar.value = playbackIndex;
  if (playbackIndex >= 0) {
    document.getElementById('playback-date').textContent =
      (allEvents[playbackIndex].date_time || '').substring(0, 10);
    document.getElementById('playback-count').textContent =
      `${playbackIndex + 1} / ${allEvents.length}`;
  } else {
    document.getElementById('playback-date').textContent = '—';
    document.getElementById('playback-count').textContent = `0 / ${allEvents.length}`;
  }
}

function syncLeftPanel(index) {
  const items = document.querySelectorAll('.event-item');
  items.forEach((item, i) => item.classList.toggle('active', i === index));
  if (items[index]) items[index].scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// --- 事件列表 ---
function renderEventList() {
  const list = document.getElementById('event-list');
  list.innerHTML = '';
  allEvents.forEach((event, idx) => {
    const title = currentLang === 'zh' && event.title_zh ? event.title_zh : event.title;
    const item = document.createElement('div');
    item.className = 'event-item';
    if (currentEvent && currentEvent.id === event.id) item.classList.add('active');
    item.innerHTML = `
      <div class="event-title-row">
        <div class="event-risk risk-${event.risk_level}"></div>
        <span>${title}</span>
      </div>
      <div class="event-meta">${(event.date_time || '').substring(0, 10)} · ${event.city || ''} · ${event.country || ''}</div>
    `;
    item.addEventListener('click', () => {
      if (isPlaying) pause();
      jumpTo(idx);
    });
    list.appendChild(item);
  });
}

// --- 事件详情 ---
function showDetail(event) {
  const L = LANG[currentLang];
  const color = getRiskColor(event.risk_level);
  const title = currentLang === 'zh' && event.title_zh ? event.title_zh : event.title;
  const summary = currentLang === 'zh' && event.summary_zh ? event.summary_zh : event.summary;
  document.getElementById('event-detail').innerHTML = `
    <div class="detail-title">${title}</div>
    <div class="detail-row">${L.date} <span>${(event.date_time || '').substring(0, 10)}</span></div>
    <div class="detail-row">${L.location} <span>${event.city}, ${event.country}</span></div>
    <div class="detail-row">${L.type} <span>${(event.event_type || 'N/A').toUpperCase()}</span></div>
    <div class="detail-row">${L.target} <span>${(event.target_type || 'N/A').toUpperCase()}</span></div>
    <div class="detail-row">${L.risk} <span style="color:${color}">${(event.risk_level || 'N/A').toUpperCase()}</span></div>
    <div class="detail-row">${L.source} <span>${event.source_name}</span></div>
    <div class="detail-summary">${summary}</div>
  `;
}

// --- 态势摘要 ---
function renderSummary() {
  const data = summaryData;
  const overview = currentLang === 'zh' ? data.overview_zh : data.overview;
  const nodes = currentLang === 'zh' ? data.top_nodes_zh : data.top_nodes;
  const watch = currentLang === 'zh' ? data.watch_points_zh : data.watch_points;

  document.getElementById('summary-overview').textContent = overview;

  const nodesEl = document.getElementById('summary-nodes');
  nodesEl.innerHTML = '';
  nodes.forEach(node => {
    const tag = document.createElement('span');
    tag.className = 'node-tag';
    tag.textContent = node;
    nodesEl.appendChild(tag);
  });

  const watchEl = document.getElementById('summary-watch');
  watchEl.innerHTML = '';
  watch.forEach(point => {
    const el = document.createElement('div');
    el.className = 'watch-item';
    el.textContent = point;
    watchEl.appendChild(el);
  });
}

async function loadSummary() {
  const res = await fetch(`${API}/summary`);
  summaryData = await res.json();
  renderSummary();
}

// --- 启动 ---
async function loadEvents() {
  const res = await fetch(`${API}/events`);
  allEvents = await res.json();
  allEvents.sort((a, b) => (a.date_time || '').localeCompare(b.date_time || ''));

  const bar = document.getElementById('progress-bar');
  bar.max = allEvents.length - 1;
  bar.value = 0;
  bar.addEventListener('input', () => {
    if (isPlaying) pause();
    jumpTo(parseInt(bar.value));
  });

  document.getElementById('playback-count').textContent = `0 / ${allEvents.length}`;
  renderEventList();
}

async function exportMap() {
  const btn = document.getElementById('export-btn');
  btn.textContent = '... WAIT';
  btn.disabled = true;

  try {
    const mapEl = document.getElementById('map');
    const mapRect = mapEl.getBoundingClientRect();
    const W = Math.round(mapRect.width);
    const H = Math.round(mapRect.height);

    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');

    // 背景色
    ctx.fillStyle = '#080808';
    ctx.fillRect(0, 0, W, H);

    // 直接从已加载的瓦片 img 元素绘制
    const tiles = mapEl.querySelectorAll('img.leaflet-tile');
    tiles.forEach(img => {
      if (!img.complete) return;
      const r = img.getBoundingClientRect();
      const x = Math.round(r.left - mapRect.left);
      const y = Math.round(r.top - mapRect.top);
      try {
        ctx.drawImage(img, x, y, Math.round(r.width), Math.round(r.height));
      } catch (e) {}
    });

    // 绘制 SVG 覆盖层（标记点、箭头、国家边界）
    const panes = ['leaflet-overlay-pane', 'leaflet-marker-pane'];
    for (const pane of panes) {
      const el = mapEl.querySelector('.' + pane);
      if (!el) continue;
      const svgs = el.querySelectorAll('svg');
      svgs.forEach(svg => {
        const r = svg.getBoundingClientRect();
        const x = Math.round(r.left - mapRect.left);
        const y = Math.round(r.top - mapRect.top);
        const xml = new XMLSerializer().serializeToString(svg);
        const blob = new Blob([xml], { type: 'image/svg+xml' });
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => { ctx.drawImage(img, x, y); URL.revokeObjectURL(url); };
        img.src = url;
      });
      // divIcon 标记点
      const divIcons = el.querySelectorAll('.leaflet-marker-icon');
      divIcons.forEach(div => {
        const r = div.getBoundingClientRect();
        const x = Math.round(r.left - mapRect.left);
        const y = Math.round(r.top - mapRect.top);
        const inner = div.querySelector('div');
        if (!inner) return;
        const bg = inner.style.background || '#888';
        ctx.fillStyle = bg;
        ctx.fillRect(x, y, Math.round(r.width), Math.round(r.height));
      });
    }

    // 等待 SVG 异步绘制完成
    await new Promise(r => setTimeout(r, 300));

    const link = document.createElement('a');
    link.download = `map-export-${new Date().toISOString().substring(0,10)}.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
  } catch (e) {
    console.error(e);
  }

  btn.textContent = '↓ EXPORT';
  btn.disabled = false;
}

loadEvents();
loadSummary();
loadDataStatus();
applyLang();

// ═══════════════════════════════════════
// Risk Bubble + Event Type Icons Layer
// ═══════════════════════════════════════

const EVENT_ICONS = {
  airstrike: '✈', military_action: '✈', drone_strike: '✈',
  naval_attack: '🚢', missile: '🚀',
  diplomatic: '🤝', political: '🏛',
  economic: '💰', humanitarian: '🏥',
  other: '⚡',
};

let bubbleLayerGroup = null;
let bubbleVisible = false;

function toggleHeatmap() {
  if (bubbleVisible) {
    if (bubbleLayerGroup) { map.removeLayer(bubbleLayerGroup); }
    bubbleVisible = false;
    document.getElementById('heat-btn').classList.remove('active');
  } else {
    updateBubbles();
    bubbleVisible = true;
    document.getElementById('heat-btn').classList.add('active');
    map.on('zoomend', _onZoomUpdateBubbles);
  }
}

function _onZoomUpdateBubbles() {
  if (bubbleVisible) updateBubbles();
}

function updateBubbles() {
  if (bubbleLayerGroup) { map.removeLayer(bubbleLayerGroup); }
  bubbleLayerGroup = L.layerGroup();

  const valid = allEvents.filter(e => e.latitude && e.longitude);
  if (valid.length === 0) return;

  // Cluster events by proximity (round coords to ~50km grid)
  const zoom = map.getZoom();
  const gridSize = zoom >= 8 ? 0.1 : zoom >= 6 ? 0.5 : 1.5;
  const clusters = {};

  valid.forEach(e => {
    const key = `${(Math.round(e.latitude / gridSize) * gridSize).toFixed(2)},${(Math.round(e.longitude / gridSize) * gridSize).toFixed(2)}`;
    if (!clusters[key]) clusters[key] = { lat: 0, lng: 0, events: [], high: 0, medium: 0, low: 0, types: {} };
    const c = clusters[key];
    c.events.push(e);
    c.lat += e.latitude;
    c.lng += e.longitude;
    c[e.risk_level || 'medium']++;
    const t = e.event_type || 'other';
    c.types[t] = (c.types[t] || 0) + 1;
  });

  const isDetailed = zoom >= 7;

  Object.values(clusters).forEach(c => {
    const n = c.events.length;
    const lat = c.lat / n;
    const lng = c.lng / n;

    if (isDetailed && n <= 3) {
      // Zoomed in: show individual type icons
      c.events.forEach(e => {
        const icon = EVENT_ICONS[e.event_type] || EVENT_ICONS.other;
        const color = e.risk_level === 'high' ? '#ff2222' : e.risk_level === 'medium' ? '#ff8800' : '#888888';
        const marker = L.marker([e.latitude, e.longitude], {
          icon: L.divIcon({
            className: '',
            html: `<div class="event-type-icon" style="color:${color}">${icon}</div>`,
            iconSize: [24, 24],
            iconAnchor: [12, 12],
          }),
        });
        const title = currentLang === 'zh' && e.title_zh ? e.title_zh : e.title;
        marker.bindPopup(`<div class="event-popup">
          <div class="event-popup-title">${icon} ${title}</div>
          <div class="event-popup-meta">${(e.date_time||'').substring(0,10)} · ${e.city || ''} · ${(e.risk_level||'').toUpperCase()}</div>
        </div>`, { className: 'clean-popup' });
        bubbleLayerGroup.addLayer(marker);
      });
    } else {
      // Zoomed out or dense: show aggregate bubble
      const maxRisk = c.high > 0 ? 'high' : c.medium > 0 ? 'medium' : 'low';
      const color = maxRisk === 'high' ? '#ff2222' : maxRisk === 'medium' ? '#ff8800' : '#888888';
      const glow = maxRisk === 'high' ? 'rgba(255,34,51,0.25)' : maxRisk === 'medium' ? 'rgba(255,136,0,0.2)' : 'rgba(136,136,136,0.15)';
      const size = Math.min(18 + n * 6, 60);

      // Top 3 event types as icons
      const topTypes = Object.entries(c.types).sort((a, b) => b[1] - a[1]).slice(0, 3);
      const typeIcons = topTypes.map(([t]) => EVENT_ICONS[t] || '⚡').join('');

      const marker = L.marker([lat, lng], {
        icon: L.divIcon({
          className: '',
          html: `<div class="risk-bubble" style="width:${size}px;height:${size}px;background:${color};box-shadow:0 0 ${size/2}px ${glow}">
                   <span class="bubble-count">${n}</span>
                   <span class="bubble-types">${typeIcons}</span>
                 </div>`,
          iconSize: [size, size],
          iconAnchor: [size / 2, size / 2],
        }),
      });

      // Popup with breakdown
      const city = c.events[0].city || c.events[0].country || '';
      const breakdown = topTypes.map(([t, cnt]) =>
        `<div class="type-row"><span><span class="type-icon">${EVENT_ICONS[t]||'⚡'}</span>${t.replace('_',' ')}</span><span class="type-count">${cnt}</span></div>`
      ).join('');
      marker.bindPopup(`<div class="bubble-popup">
        <div class="bubble-popup-header">${city} · ${n} events</div>
        <div class="bubble-popup-risk">
          ${c.high ? `<span class="risk-high">HIGH ${c.high}</span>` : ''}
          ${c.medium ? `<span class="risk-med">MED ${c.medium}</span>` : ''}
          ${c.low ? `<span class="risk-low">LOW ${c.low}</span>` : ''}
        </div>
        <div class="bubble-popup-types">${breakdown}</div>
      </div>`, { className: 'clean-popup', maxWidth: 240 });

      bubbleLayerGroup.addLayer(marker);
    }
  });

  bubbleLayerGroup.addTo(map);
}

// ═══════════════════════════════════════
// 数据刷新 & 自动更新
// ═══════════════════════════════════════

async function refreshData() {
  const btn = document.getElementById('refresh-btn');
  btn.textContent = '... FETCHING';
  btn.disabled = true;

  try {
    // Trigger backend fetch and wait for completion
    const res = await fetch(`${API}/events/refresh`, { method: 'POST' });
    const data = await res.json();
    const newCount = data.result?.new_events || 0;

    // Reload events from DB
    await reloadEvents();
    await loadSummary();
    await loadDataStatus();

    btn.textContent = newCount > 0 ? `+${newCount} NEW` : 'NO NEW';
    setTimeout(() => { btn.textContent = '↻ REFRESH'; }, 3000);
  } catch (e) {
    console.error('Refresh failed:', e);
    btn.textContent = 'ERROR';
    setTimeout(() => { btn.textContent = '↻ REFRESH'; }, 3000);
  }

  btn.disabled = false;
}

async function reloadEvents() {
  const res = await fetch(`${API}/events`);
  const newEvents = await res.json();
  newEvents.sort((a, b) => (a.date_time || '').localeCompare(b.date_time || ''));

  const hadMore = newEvents.length > allEvents.length;
  allEvents = newEvents;

  // Update progress bar range
  const bar = document.getElementById('progress-bar');
  bar.max = allEvents.length - 1;

  // Re-render event list
  renderEventList();
  document.getElementById('playback-count').textContent =
    `${playbackIndex + 1 > 0 ? playbackIndex + 1 : 0} / ${allEvents.length}`;

  if (hadMore) {
    console.log(`Data updated: now ${allEvents.length} events`);
  }
}

async function loadDataStatus() {
  try {
    const res = await fetch(`${API}/events/status`);
    const data = await res.json();
    const el = document.getElementById('data-status');
    if (el) {
      const pending = data.pending_count ? ` | ${data.pending_count} PENDING` : '';
      const lastFetch = data.last_fetch
        ? `LAST: ${data.last_fetch.fetched_at || 'N/A'}`
        : 'NO FETCH YET';
      el.textContent = `[${data.event_count} EVENTS${pending}] ${lastFetch}`;
    }
  } catch (e) {}
}

// Auto-check for new pending events every 5 minutes
setInterval(async () => {
  await loadDataStatus();
  await loadPendingEvents();
}, 5 * 60 * 1000);

// ═══════════════════════════════════════
// Left Panel Tabs + Review System
// ═══════════════════════════════════════

let pendingEvents = [];

function switchLeftTab(tab) {
  document.querySelectorAll('.left-tab').forEach(b => b.classList.remove('active'));
  document.querySelector(`.left-tab[data-tab="${tab}"]`).classList.add('active');
  document.getElementById('tab-events').style.display = tab === 'events' ? 'block' : 'none';
  document.getElementById('tab-pending').style.display = tab === 'pending' ? 'block' : 'none';
  if (tab === 'pending') loadPendingEvents();
}

async function loadPendingEvents() {
  try {
    const res = await fetch(`${API}/events/pending`);
    pendingEvents = await res.json();
    renderPendingList();
    updatePendingBadge();
  } catch (e) {
    console.error('Failed to load pending:', e);
  }
}

function updatePendingBadge() {
  const badge = document.getElementById('pending-badge');
  if (pendingEvents.length > 0) {
    badge.textContent = pendingEvents.length;
    badge.style.display = 'inline';
  } else {
    badge.style.display = 'none';
  }
}

function renderPendingList() {
  const list = document.getElementById('pending-list');
  if (pendingEvents.length === 0) {
    list.innerHTML = `<div class="no-select">${LANG[currentLang].noPending}</div>`;
    return;
  }
  list.innerHTML = pendingEvents.map(ev => {
    const title = currentLang === 'zh' && ev.title_zh ? ev.title_zh : ev.title;
    const summary = currentLang === 'zh' && ev.summary_zh ? ev.summary_zh : ev.summary;
    const conf = Math.round((ev.confidence || 0) * 100);
    const hasCoords = ev.latitude && ev.longitude;
    return `
      <div class="pending-card" data-id="${ev.id}">
        <div class="pending-title">${title}</div>
        <div class="pending-meta">
          ${(ev.date_time || '').substring(0, 10)} · ${ev.city || ev.location_name || ''}
          ${ev.country ? ' · ' + ev.country : ''}
        </div>
        <div class="pending-summary">${summary}</div>
        <div class="pending-info">
          <span class="pending-tag tag-${(ev.risk_level || 'medium')}">${(ev.risk_level || 'N/A').toUpperCase()}</span>
          <span class="pending-tag">${(ev.event_type || 'other').toUpperCase()}</span>
          <span class="pending-conf">CONF ${conf}%</span>
          <span class="pending-quality quality-${ev.quality >= 80 ? 'high' : ev.quality >= 60 ? 'med' : 'low'}">Q${ev.quality || '?'}</span>
          ${hasCoords ? '<span class="pending-geo">📍</span>' : `<span class="pending-geo no-geo">${LANG[currentLang].noGps}</span>`}
          <span class="pending-source">${ev.source_name || ''}</span>
        </div>
        ${(ev.similar_existing && ev.similar_existing.length > 0) ? `
          <div class="pending-similar-warn">
            ${LANG[currentLang].similar}: ${ev.similar_existing.map(s => currentLang === 'zh' ? (s.title_zh || s.title) : s.title).join('; ')}
          </div>
        ` : ''}
        <div class="pending-actions-row">
          <button class="btn-approve" onclick="approveOne(${ev.id})">✓ ${LANG[currentLang].approve}</button>
          <button class="btn-reject" onclick="rejectOne(${ev.id})">✕ ${LANG[currentLang].reject}</button>
          <button class="btn-preview" onclick="previewPending(${ev.id})">👁 ${LANG[currentLang].preview}</button>
        </div>
      </div>
    `;
  }).join('');
}

async function approveOne(id) {
  try {
    await fetch(`${API}/events/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id }),
    });
    // Remove from pending, reload map events
    pendingEvents = pendingEvents.filter(e => e.id !== id);
    renderPendingList();
    updatePendingBadge();
    await reloadEvents();
    await loadDataStatus();
  } catch (e) {
    console.error('Approve failed:', e);
  }
}

async function rejectOne(id) {
  try {
    await fetch(`${API}/events/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id }),
    });
    pendingEvents = pendingEvents.filter(e => e.id !== id);
    renderPendingList();
    updatePendingBadge();
  } catch (e) {
    console.error('Reject failed:', e);
  }
}

async function approveAll() {
  const btn = document.getElementById('approve-all-btn');
  btn.disabled = true;
  btn.textContent = '...';
  try {
    const res = await fetch(`${API}/events/approve-all`, { method: 'POST' });
    const data = await res.json();
    pendingEvents = [];
    renderPendingList();
    updatePendingBadge();
    await reloadEvents();
    await loadDataStatus();
    btn.textContent = `✓ ${data.count} APPROVED`;
    setTimeout(() => { btn.textContent = '✓ APPROVE ALL'; }, 2000);
  } catch (e) {
    console.error('Approve all failed:', e);
    btn.textContent = 'ERROR';
    setTimeout(() => { btn.textContent = '✓ APPROVE ALL'; }, 2000);
  }
  btn.disabled = false;
}

let previewMarker = null;
function previewPending(id) {
  const ev = pendingEvents.find(e => e.id === id);
  if (!ev || !ev.latitude || !ev.longitude) return;

  // Remove old preview marker
  if (previewMarker) { map.removeLayer(previewMarker); }

  // Add temporary blue preview marker
  const icon = L.divIcon({
    className: '',
    html: `<div style="width:12px;height:12px;background:#4488ff;border:2px solid #fff;border-radius:50%;box-shadow:0 0 10px #4488ff;animation:pulse-refresh 1s infinite;"></div>`,
    iconSize: [12, 12],
    iconAnchor: [6, 6]
  });
  previewMarker = L.marker([ev.latitude, ev.longitude], { icon }).addTo(map);
  const title = currentLang === 'zh' && ev.title_zh ? ev.title_zh : ev.title;
  previewMarker.bindPopup(`
    <div style="font-family:monospace;font-size:11px;color:#4488ff;background:#0f0f0f;padding:6px;border:1px solid #4488ff44">
      <b>[PENDING] ${title}</b><br>
      <span style="color:#555">${ev.city || ''}, ${ev.country || ''}</span>
    </div>
  `).openPopup();
  map.flyTo([ev.latitude, ev.longitude], 7, { duration: 1 });
}

// Load pending count on startup
loadPendingEvents();

// ═══════════════════════════════════════
// 位置搜索（C: 本地事件 + A: Nominatim 兜底）
// ═══════════════════════════════════════

const searchInput = document.getElementById('search-input');
const searchResults = document.getElementById('search-results');
let searchMarker = null; // Nominatim 临时标记
let searchDebounce = null;

// 清除 Nominatim 临时标记
function clearSearchMarker() {
  if (searchMarker) { map.removeLayer(searchMarker); searchMarker = null; }
}

// C: 本地事件模糊搜索
function searchLocal(query) {
  const q = query.toLowerCase();
  return allEvents.filter(ev =>
    (ev.title && ev.title.toLowerCase().includes(q)) ||
    (ev.title_zh && ev.title_zh.includes(query)) ||
    (ev.city && ev.city.toLowerCase().includes(q)) ||
    (ev.country && ev.country.toLowerCase().includes(q))
  ).slice(0, 5);
}

// A: Nominatim 全球地名搜索
async function searchNominatim(query) {
  const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(query)}&format=json&limit=5&accept-language=${currentLang === 'zh' ? 'zh' : 'en'}`;
  const res = await fetch(url, { headers: { 'User-Agent': 'SpatialSituationDemo/1.0' } });
  return await res.json();
}

// 渲染搜索结果下拉
function renderSearchResults(localResults, nominatimResults) {
  searchResults.innerHTML = '';

  if (localResults.length === 0 && nominatimResults.length === 0) {
    searchResults.innerHTML = '<div class="search-item search-empty">NO RESULTS</div>';
    searchResults.style.display = 'block';
    return;
  }

  // 本地事件结果
  localResults.forEach(ev => {
    const title = currentLang === 'zh' && ev.title_zh ? ev.title_zh : ev.title;
    const div = document.createElement('div');
    div.className = 'search-item search-event';
    div.innerHTML = `<span class="search-tag">EVENT</span> ${title} <span class="search-meta">${ev.city}</span>`;
    div.addEventListener('click', () => {
      clearSearchMarker();
      const idx = allEvents.findIndex(e => e.id === ev.id);
      if (idx >= 0) jumpTo(idx);
      closeSearch();
    });
    searchResults.appendChild(div);
  });

  // Nominatim 地名结果
  nominatimResults.forEach(place => {
    const div = document.createElement('div');
    div.className = 'search-item search-place';
    div.innerHTML = `<span class="search-tag tag-geo">GEO</span> ${place.display_name.substring(0, 60)}`;
    div.addEventListener('click', () => {
      clearSearchMarker();
      const lat = parseFloat(place.lat);
      const lon = parseFloat(place.lon);
      map.flyTo([lat, lon], 10, { duration: 1.5 });

      // 放一个临时标记
      const icon = L.divIcon({
        className: '',
        html: `<div style="width:12px;height:12px;background:#4488ff;border:2px solid #ffffff;border-radius:50%;box-shadow:0 0 10px #4488ff;"></div>`,
        iconSize: [12, 12],
        iconAnchor: [6, 6]
      });
      searchMarker = L.marker([lat, lon], { icon }).addTo(map);
      searchMarker.bindPopup(`
        <div style="font-family:monospace;font-size:11px;color:#cccccc;background:#0f0f0f;padding:6px;border:1px solid #333">
          <b>${place.display_name.split(',')[0]}</b><br>
          <span style="color:#555">${place.display_name}</span>
        </div>
      `).openPopup();
      closeSearch();
    });
    searchResults.appendChild(div);
  });

  searchResults.style.display = 'block';
}

function closeSearch() {
  searchResults.style.display = 'none';
  searchInput.value = '';
}

// 输入事件：实时搜本地，延迟搜 Nominatim
searchInput.addEventListener('input', () => {
  const q = searchInput.value.trim();
  if (!q) { searchResults.style.display = 'none'; return; }

  // 即时显示本地结果
  const local = searchLocal(q);
  renderSearchResults(local, []);

  // 延迟 500ms 搜 Nominatim（避免打字时频繁请求）
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(async () => {
    try {
      const geo = await searchNominatim(q);
      const localNow = searchLocal(searchInput.value.trim());
      renderSearchResults(localNow, geo);
    } catch (e) {
      console.warn('Nominatim search failed:', e);
    }
  }, 500);
});

// 回车直接搜
searchInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    clearTimeout(searchDebounce);
    const q = searchInput.value.trim();
    if (!q) return;
    const local = searchLocal(q);
    (async () => {
      try {
        const geo = await searchNominatim(q);
        renderSearchResults(local, geo);
      } catch (e) {
        renderSearchResults(local, []);
      }
    })();
  }
});

// 点击外部关闭搜索结果
document.addEventListener('click', (e) => {
  if (!e.target.closest('#search-box')) {
    searchResults.style.display = 'none';
  }
});

// ESC 关闭
searchInput.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeSearch();
});

// ═══════════════════════════════════════
// Actor Relationship Graph (D3 Force)
// ═══════════════════════════════════════

const RELATION_COLORS = {
  airstrike: '#ff2233', military_action: '#ff2233', drone_strike: '#ff2233',
  naval_attack: '#ff8800',
  diplomatic: '#4488ff', political: '#4488ff',
  economic: '#22cc66', humanitarian: '#22cc66',
  other: '#52526a',
};

function openGraph() {
  document.getElementById('modal-graph').style.display = 'flex';
  renderGraph();
}

function closeGraph() {
  document.getElementById('modal-graph').style.display = 'none';
  document.getElementById('graph-container').innerHTML = '';
}

function _buildGraphData() {
  const nodeMap = {};
  const edgeMap = {};

  allEvents.forEach(ev => {
    const actors = ev.actors || [];
    const type = ev.event_type || 'other';

    actors.forEach(a => {
      if (!a) return;
      if (!nodeMap[a]) nodeMap[a] = { id: a, count: 0, types: {} };
      nodeMap[a].count++;
      nodeMap[a].types[type] = (nodeMap[a].types[type] || 0) + 1;
    });

    // Create edges between all pairs of actors in same event
    for (let i = 0; i < actors.length; i++) {
      for (let j = i + 1; j < actors.length; j++) {
        if (!actors[i] || !actors[j]) continue;
        const key = [actors[i], actors[j]].sort().join('||');
        if (!edgeMap[key]) edgeMap[key] = { source: actors[i], target: actors[j], count: 0, types: {} };
        edgeMap[key].count++;
        edgeMap[key].types[type] = (edgeMap[key].types[type] || 0) + 1;
      }
    }
  });

  const nodes = Object.values(nodeMap).filter(n => n.count >= 1);
  const edges = Object.values(edgeMap);

  // Determine dominant type for each edge
  edges.forEach(e => {
    e.dominantType = Object.entries(e.types).sort((a, b) => b[1] - a[1])[0]?.[0] || 'other';
  });

  return { nodes, edges };
}

function renderGraph() {
  const container = document.getElementById('graph-container');
  container.innerHTML = '';

  const { nodes, edges } = _buildGraphData();
  if (nodes.length === 0) {
    container.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--dim);letter-spacing:2px;font-size:11px">NO ACTOR DATA</div>';
    return;
  }

  const rect = container.getBoundingClientRect();
  const W = rect.width || 800;
  const H = rect.height || 500;

  const svg = d3.select(container)
    .append('svg')
    .attr('width', W)
    .attr('height', H);

  // Arrow markers for directed edges
  const defs = svg.append('defs');
  ['#ff2233', '#ff8800', '#4488ff', '#52526a', '#22cc66'].forEach(color => {
    defs.append('marker')
      .attr('id', `arrow-${color.slice(1)}`)
      .attr('viewBox', '0 0 10 6')
      .attr('refX', 28).attr('refY', 3)
      .attr('markerWidth', 8).attr('markerHeight', 6)
      .attr('orient', 'auto')
      .append('path')
      .attr('d', 'M0,0 L10,3 L0,6 Z')
      .attr('fill', color)
      .attr('opacity', 0.6);
  });

  const maxCount = Math.max(...nodes.map(n => n.count), 1);

  const simulation = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(edges).id(d => d.id).distance(120).strength(0.4))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(W / 2, H / 2))
    .force('collision', d3.forceCollide().radius(d => 14 + (d.count / maxCount) * 20));

  // Edges
  const link = svg.append('g')
    .selectAll('line')
    .data(edges)
    .enter().append('line')
    .attr('stroke', d => RELATION_COLORS[d.dominantType] || '#52526a')
    .attr('stroke-width', d => Math.min(1 + d.count * 0.8, 5))
    .attr('stroke-opacity', 0.35)
    .attr('marker-end', d => {
      const c = RELATION_COLORS[d.dominantType] || '#52526a';
      return `url(#arrow-${c.slice(1)})`;
    });

  // Nodes
  const node = svg.append('g')
    .selectAll('g')
    .data(nodes)
    .enter().append('g')
    .attr('cursor', 'pointer')
    .call(d3.drag()
      .on('start', (event, d) => { if (!event.active) simulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
      .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y; })
      .on('end', (event, d) => { if (!event.active) simulation.alphaTarget(0); d.fx = null; d.fy = null; })
    );

  // Node circles
  node.append('circle')
    .attr('r', d => 8 + (d.count / maxCount) * 16)
    .attr('fill', d => {
      const topType = Object.entries(d.types).sort((a, b) => b[1] - a[1])[0]?.[0] || 'other';
      return RELATION_COLORS[topType] || '#52526a';
    })
    .attr('fill-opacity', 0.7)
    .attr('stroke', 'rgba(255,255,255,0.1)')
    .attr('stroke-width', 1);

  // Node labels
  node.append('text')
    .text(d => d.id)
    .attr('dy', d => -(12 + (d.count / maxCount) * 16))
    .attr('text-anchor', 'middle')
    .attr('fill', 'rgba(200,200,220,0.8)')
    .attr('font-size', '9px')
    .attr('font-family', "'Courier New', monospace")
    .attr('letter-spacing', '0.5px');

  // Count label inside node
  node.append('text')
    .text(d => d.count)
    .attr('dy', '3.5px')
    .attr('text-anchor', 'middle')
    .attr('fill', '#fff')
    .attr('font-size', '9px')
    .attr('font-family', "'Courier New', monospace")
    .attr('font-weight', '600');

  // Hover interaction
  node.on('mouseover', function(event, d) {
    // Highlight connected edges
    link.attr('stroke-opacity', l =>
      (l.source.id === d.id || l.target.id === d.id) ? 0.9 : 0.08
    ).attr('stroke-width', l =>
      (l.source.id === d.id || l.target.id === d.id) ? Math.min(2 + l.count, 6) : 1
    );
    // Dim unconnected nodes
    const connected = new Set();
    edges.forEach(e => {
      if (e.source.id === d.id) connected.add(e.target.id);
      if (e.target.id === d.id) connected.add(e.source.id);
    });
    connected.add(d.id);
    node.select('circle').attr('fill-opacity', n => connected.has(n.id) ? 0.9 : 0.15);
    node.select('text').attr('fill', n => connected.has(n.id) ? 'rgba(200,200,220,0.9)' : 'rgba(200,200,220,0.15)');
  }).on('mouseout', function() {
    link.attr('stroke-opacity', 0.35).attr('stroke-width', d => Math.min(1 + d.count * 0.8, 5));
    node.select('circle').attr('fill-opacity', 0.7);
    node.select('text').attr('fill', 'rgba(200,200,220,0.8)');
  });

  // Tick
  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x).attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
    node.attr('transform', d => `translate(${d.x},${d.y})`);
  });
}
