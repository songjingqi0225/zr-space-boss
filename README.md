# 峥嵘空间智能决策系统

> Zheng Rong Spatial Intelligence Decision System
>
> AI-powered geopolitical intelligence platform with multi-model debate, Superforecaster calibration, and self-correcting predictions.

## Core Concept

Use AI to rebuild a micro intelligence agency — multiple models play analyst roles (Hawk, Dove, Devil's Advocate, Judge), producing more reliable assessments through structured debate. The system learns from its own mistakes via retrospective validation and lesson injection.

---

## Features

### 1. Map Situation (地图态势)
- Interactive event map (Leaflet) with dark/satellite/topo layers
- Event timeline with playback control and directional arrows
- Country border highlighting for affected nations
- Risk bubble overlay (aggregated clusters by severity)
- Actor relationship graph (D3.js force-directed)
- Auto event fetching (Tavily + AI extraction, every 6h)
- Event review system (pending → approve/reject)
- Smart dedup (exact title + fuzzy: date/country/keyword overlap ≥40%)
- Chinese / English language toggle (i18n)

### 2. AI Agent Analysis (智能研判)
- **Bilingual web search** (auto Chinese↔English query translation)
- AI event extraction with quality scoring (0-100, <60 filtered)
- **Multi-model debate**: GPT-4o (Hawk) + DeepSeek (Dove) + Claude (Devil + Judge)
- SSE streaming (debate cards in real-time)
- Deep intelligence report (executive summary, 4 scenarios with indicators, timeline, recommendations, counter-evidence)
- Follow-up Q&A with suggested questions
- Ultimate report generation
- PDF & Word export
- **Topic-linked workflow**: jump from wargaming page with keywords pre-filled, push results back to topic
- **Voice Assistant "小峥"**:
  - Push-to-talk (hold Space) or toggle continuous listening
  - Local fast commands (search, analyze, select — instant, no API call)
  - AI intent recognition for complex commands
  - Speech correction (fixes misrecognized Chinese via DeepSeek)
  - Conversational chat mode
  - Auto-broadcasts analysis conclusions via TTS

### 3. Strategic Wargaming (战略推演)
- 10 active topics (Taiwan, Russia-Ukraine, North Korea, South China Sea, Iran, Israel-Hamas, US-China tech war, Crete)
- Hero probability display with color-coded direction
- D3 horizontal timeline (events + staggered prediction markers)
- D3 probability trend curve with base rate reference line
- Signal discovery + related analyses panel
- Two-column layout: timeline/signals (left) + predictions/retrospect (right)
- **"Go to Intel" button**: jump to agent page with keywords pre-filled, results push back
- **What-If Sandbox**: input hypothesis → Tavily searches historical precedents → AI cascade analysis with direct impacts, chain reactions, timeline, topic probability changes, wildcard
- **Superforecaster Calibration**:
  - Base rate injection (historical frequency → adjustment chain → final probability)
  - Extreme probability anchoring check (>80% or <10% triggers counter-evidence review)
  - Brier Score tracking (per-prediction + per-model averages, color-coded)
- **Retrospective self-correction**: search actual outcomes → score accuracy → extract lessons → inject into future prompts
- Model scorecard (accuracy + Brier Score per model)
- Monitor mode (auto-scan signals every 12h)

### 4. Video Generation (视频生成)
- AI scene descriptions → FAL.ai image generation
- 7 Ken Burns motion types (zoom-in/out, pan-left/right/up, drift)
- Crossfade transitions (0.8s)
- Centered title/conclusion pages vs bottom-bar body scenes
- Probability number animation (ease-out counter with glow)
- Ambient BGM (numpy-generated drone + breath modulation + pulse)
- Auto temp file cleanup

### 5. RECON Analysis (卫星侦察)
- Satellite imagery with rectangle selection
- Multi-model vision analysis (GPT-4o / Claude / Gemini / Kimi)
- Facility detection with bounding box annotations
- PIN annotations (create / delete / persist)

### 6. 3D Generation (3D 生成)
- Image-to-3D model (FAL.ai TRELLIS / TripoSG)
- Satellite → depth estimation → 3D terrain (Three.js)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Vanilla HTML/JS/CSS, D3.js, Leaflet.js, Chart.js, Three.js |
| Backend | Python FastAPI + Uvicorn |
| Database | SQLite (WAL mode, thread-safe, auto-migration) |
| AI Models | GPT-4o / DeepSeek / Claude / Kimi / Gemini (auto-assignment) |
| Search | Tavily API (bilingual: auto Chinese↔English) |
| Image Gen | FAL.ai (Flux / SDXL) |
| Video | moviepy + PIL + numpy |
| Voice | Web Speech API (STT) + OpenAI TTS + DeepSeek (correction/intent) |
| Scheduler | APScheduler (configurable intervals) |
| Config | Centralized config.py for all parameters |

---

## Quick Start

### 1. Install
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure
Create `backend/.env` (see `.env.example`):
```
TAVILY_API_KEY=your_tavily_key
DEEPSEEK_API_KEY=your_deepseek_key
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_claude_key
MOONSHOT_API_KEY=your_kimi_key
GEMINI_API_KEY=your_gemini_key
FAL_KEY=your_fal_key
```

### 3. Start
```bash
# Windows one-click
start.bat

# Or manually
cd backend && uvicorn app:app --port 8000 &
cd frontend && python -m http.server 5500 &
```

### 4. Open
- Map: http://localhost:5500
- Agent: http://localhost:5500/agent/
- Wargaming: http://localhost:5500/topics.html
- RECON: http://localhost:5500/analyze.html
- 3D: http://localhost:5500/generate.html

---

## Project Structure

```
backend/
├── config.py                       # Centralized configuration (all magic numbers)
├── db/                             # Database package
│   ├── connection.py               # Connection, tables, migrations
│   ├── events.py                   # Event CRUD + smart dedup
│   ├── topics.py                   # Topics / predictions / signals / snapshots
│   └── analysis.py                 # Analysis log, evolution log, data overview
├── agent/
│   ├── engine.py                   # Multi-model debate + calibration system
│   ├── extractor.py                # Event extraction + quality scoring
│   ├── search.py                   # Tavily bilingual search
│   ├── routes.py                   # Agent API + voice intent + speech correction
│   ├── video.py                    # Video generation (v2: transitions/motion/BGM)
│   └── export.py                   # PDF & Word export
├── routes/
│   ├── topics.py                   # Wargaming API + What-If + Brier Score
│   ├── events.py                   # Event API + review
│   ├── gen3d.py                    # 3D generation API
│   └── vision.py                   # RECON vision API
├── app.py                          # FastAPI entry point
├── scheduler.py                    # Auto-fetch + monitor scan
└── requirements.txt

frontend/
├── agent/                          # Agent page (debate + voice assistant)
│   ├── index.html
│   ├── agent.js                    # Debate UI + voice assistant + push-to-talk
│   └── style.css
├── index.html + app.js             # Map page
├── topics.html/js/css              # Wargaming page + What-If sandbox
├── analyze.html                    # RECON page
├── generate.html                   # 3D generation page
├── nav.js                          # Shared navigation + i18n
├── config.js                       # API endpoint config
└── style.css                       # Global styles + design tokens
```

---

## Background Costs

| Process | Frequency | Model Used | Cost |
|---------|-----------|------------|------|
| Auto event fetch | Every 6h | Tavily + DeepSeek | ~$0.02/cycle |
| Monitor scan (10 topics) | Every 12h | Tavily + DeepSeek | ~$0.20/cycle |
| Voice intent | Per utterance | DeepSeek | ~$0.001 |
| Speech correction | Per utterance | DeepSeek | ~$0.001 |
| Bilingual translate | Per search | DeepSeek | ~$0.001 |
| What-If analysis | Manual | Tavily + user-selected model | ~$0.05 |
| **Deep debate** | **Manual** | **GPT-4o + Claude** | **~$0.30-0.80/session** |
| Anchoring check | Auto (extreme prob) | Same as scan model | ~$0.01 |

> Claude is only used during manual multi-model debate (Devil's Advocate + Judge roles). All background tasks and voice features use DeepSeek exclusively.

---

## Configuration

All system parameters are centralized in `backend/config.py`:

```python
DEBATE_MAX_ROUNDS = 8           # Max debate rounds
QUALITY_THRESHOLD = 60          # Min event quality score
SEARCH_MAX_RESULTS = 10         # Results per search
FETCH_INTERVAL_HOURS = 6        # Auto-fetch cycle
VIDEO_FPS = 24                  # Video frame rate
# ... 25+ configurable parameters
```

Change a value in one place → takes effect everywhere.
