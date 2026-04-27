"""
Centralized configuration — all magic numbers in one place.
Change a value here, it takes effect everywhere.
"""

# ════════════════════════════════════════
# Debate Engine
# ════════════════════════════════════════
DEBATE_MAX_ROUNDS = 8               # Maximum debate rounds before forced convergence
DEBATE_CONVERGE_THRESHOLD = 3       # Stance gap ≤ this = converged
DEBATE_PARALLEL_WORKERS = 2         # Threads for parallel hawk/dove calls

# ════════════════════════════════════════
# Event Extraction & Quality
# ════════════════════════════════════════
QUALITY_THRESHOLD = 60              # Events below this score are filtered out
QUALITY_DEFAULT = 70                # Default quality for events without AI scoring

# ════════════════════════════════════════
# Search
# ════════════════════════════════════════
SEARCH_MAX_RESULTS = 10             # Default max results per search
SEARCH_DEFAULT_DAYS = 7             # Only search recent N days (0 = unlimited)
SEARCH_MONITOR_RESULTS = 5          # Results per monitor scan
SEARCH_WHATIF_RESULTS = 6           # Results for What-If historical precedent search
SEARCH_RETROSPECT_RESULTS = 5      # Results for retrospect actual-event search
AUTO_RETROSPECT_AFTER_DAYS = 7     # Auto-retrospect predictions older than N days
PREDICTION_EXPIRY_DAYS = 30        # Prediction validity period

# ════════════════════════════════════════
# Scheduler (Background Tasks)
# ════════════════════════════════════════
FETCH_INTERVAL_HOURS = 6            # Auto-fetch cycle interval
MONITOR_INTERVAL_HOURS = 12         # Monitor scan cycle interval
FETCH_MAX_RESULTS = 8               # Results per fetch cycle query

# ════════════════════════════════════════
# Thread Pools
# ════════════════════════════════════════
EXECUTOR_SEARCH_WORKERS = 2         # Search thread pool size
EXECUTOR_ANALYZE_WORKERS = 4        # Analysis thread pool size
EXECUTOR_TOPICS_WORKERS = 2         # Topics (predict/scan/retrospect) pool size
EXECUTOR_VIDEO_WORKERS = 1          # Video generation pool (dedicated)

# ════════════════════════════════════════
# Video Generation
# ════════════════════════════════════════
VIDEO_FPS = 24                      # Output video frame rate
VIDEO_BITRATE = "5000k"             # Output video bitrate
VIDEO_PRESET = "medium"             # ffmpeg encoding preset (fast/medium/slow)
VIDEO_CROSSFADE_DURATION = 0.8      # Crossfade transition duration (seconds)
VIDEO_PROB_ANIMATION_FPS = 12       # Probability counter animation frame rate
VIDEO_BGM_SAMPLE_RATE = 44100       # Background music sample rate
