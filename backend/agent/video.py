"""
Video generation module (v2):
1. AI generates scene prompts from topic data
2. FAL.ai generates images per scene
3. PIL overlays text (centered title/conclusion, bottom-bar for body)
4. moviepy composes with Ken Burns (zoom/pan variants), crossfade, ambient BGM
"""

import os
import json
import time
import math
import logging
import tempfile
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

logger = logging.getLogger("video")

# ── Output directory ──
VIDEO_DIR = Path(__file__).resolve().parent.parent / "data" / "videos"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)


# ════════════════════════════════════════
# Font helper
# ════════════════════════════════════════

def _get_cn_font(size: int):
    """Find a Chinese-capable font on Windows."""
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
        "C:/Windows/Fonts/simhei.ttf",     # 黑体
        "C:/Windows/Fonts/simsun.ttc",     # 宋体
        "C:/Windows/Fonts/msyhbd.ttc",     # 微软雅黑粗体
        "C:/Windows/Fonts/arial.ttf",      # Fallback
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


# ════════════════════════════════════════
# Motion types for Ken Burns
# ════════════════════════════════════════

_MOTION_TYPES = [
    "zoom_in",       # 100% → 110%
    "zoom_out",      # 110% → 100%
    "pan_left",      # slow pan from right to left
    "pan_right",     # slow pan from left to right
    "pan_up",        # slow pan from bottom to top
    "zoom_in_left",  # zoom + drift left
    "zoom_in_right", # zoom + drift right
]


def _apply_motion(frame_np, t, duration, motion_type, target_w=1280, target_h=720):
    """Apply Ken Burns motion to a single frame. Input is oversize image."""
    h, w = frame_np.shape[:2]
    progress = t / max(duration, 0.01)
    eased = progress * progress * (3 - 2 * progress)  # smoothstep

    if motion_type == "zoom_in":
        zoom = 1.0 + 0.10 * eased
    elif motion_type == "zoom_out":
        zoom = 1.10 - 0.10 * eased
    elif motion_type in ("pan_left", "pan_right", "pan_up"):
        zoom = 1.05  # slight constant zoom for panning
    elif motion_type == "zoom_in_left":
        zoom = 1.0 + 0.08 * eased
    elif motion_type == "zoom_in_right":
        zoom = 1.0 + 0.08 * eased
    else:
        zoom = 1.0 + 0.08 * eased

    crop_w = int(target_w / zoom)
    crop_h = int(target_h / zoom)

    # Center offset
    cx = (w - crop_w) // 2
    cy = (h - crop_h) // 2

    # Apply panning
    max_pan_x = (w - crop_w) // 2
    max_pan_y = (h - crop_h) // 2

    if motion_type == "pan_left":
        cx = int(max_pan_x * 2 * (1 - eased))
    elif motion_type == "pan_right":
        cx = int(max_pan_x * 2 * eased)
    elif motion_type == "pan_up":
        cy = int(max_pan_y * 2 * (1 - eased))
    elif motion_type == "zoom_in_left":
        cx = max(0, cx + int(max_pan_x * 0.4 * (1 - eased)))
    elif motion_type == "zoom_in_right":
        cx = max(0, cx - int(max_pan_x * 0.4 * (1 - eased)))

    # Clamp
    cx = max(0, min(cx, w - crop_w))
    cy = max(0, min(cy, h - crop_h))

    cropped = frame_np[cy:cy + crop_h, cx:cx + crop_w]
    # Resize back to target
    img_pil = Image.fromarray(cropped).resize((target_w, target_h), Image.BILINEAR)
    return np.array(img_pil)


# ════════════════════════════════════════
# Ambient BGM generator (no external files needed)
# ════════════════════════════════════════

def _generate_ambient_bgm(duration_sec: float, sample_rate: int = 44100) -> str:
    """
    Generate a dark ambient drone BGM using numpy.
    Low-frequency pad + subtle pulse + filtered noise.
    Returns path to WAV file.
    """
    import struct
    import wave

    n_samples = int(duration_sec * sample_rate)
    t = np.linspace(0, duration_sec, n_samples, dtype=np.float64)

    # Layer 1: Deep drone (50Hz + 75Hz, slow beat)
    drone = 0.25 * np.sin(2 * np.pi * 50 * t)
    drone += 0.15 * np.sin(2 * np.pi * 75 * t)
    drone += 0.10 * np.sin(2 * np.pi * 100 * t + 0.3)

    # Slow amplitude modulation (breathing feel, 0.08 Hz)
    breath = 0.7 + 0.3 * np.sin(2 * np.pi * 0.08 * t)
    drone *= breath

    # Layer 2: Subtle pulse (every ~4 seconds)
    pulse_freq = 0.25  # Hz
    pulse = 0.12 * np.sin(2 * np.pi * pulse_freq * t) ** 8  # sharp peaks
    pulse_tone = pulse * np.sin(2 * np.pi * 120 * t)

    # Layer 3: Filtered noise texture (very quiet)
    noise = np.random.randn(n_samples) * 0.03
    # Simple low-pass via moving average
    kernel_size = 200
    kernel = np.ones(kernel_size) / kernel_size
    noise = np.convolve(noise, kernel, mode='same')

    # Layer 4: High harmonic shimmer (very subtle)
    shimmer = 0.04 * np.sin(2 * np.pi * 220 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))

    # Mix
    audio = drone + pulse_tone + noise + shimmer

    # Fade in (3s) and fade out (4s)
    fade_in = np.minimum(t / 3.0, 1.0)
    fade_out = np.minimum((duration_sec - t) / 4.0, 1.0)
    audio *= fade_in * fade_out

    # Master volume
    audio *= 0.4

    # Normalize to prevent clipping
    peak = np.max(np.abs(audio))
    if peak > 0.95:
        audio = audio * 0.95 / peak

    # Convert to 16-bit PCM
    audio_int16 = (audio * 32767).astype(np.int16)

    # Write WAV
    wav_path = str(VIDEO_DIR / f"bgm_{int(time.time())}.wav")
    with wave.open(wav_path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())

    logger.info(f"Generated ambient BGM: {duration_sec:.1f}s → {wav_path}")
    return wav_path


# ════════════════════════════════════════
# Probability number animation
# ════════════════════════════════════════

def _create_prob_animation_frames(start_prob: float, end_prob: float,
                                   topic_name: str, duration: int = 6,
                                   fps: int = 30) -> list:
    """
    Generate frames showing a probability number counting up/down.
    Returns list of PIL Image objects.
    """
    total_frames = duration * fps
    frames = []

    font_num = _get_cn_font(72)
    font_label = _get_cn_font(24)
    font_small = _get_cn_font(16)

    for i in range(total_frames):
        progress = i / max(total_frames - 1, 1)
        # Ease out for satisfying counting feel
        eased = 1 - (1 - progress) ** 3
        current = start_prob + (end_prob - start_prob) * eased

        img = Image.new('RGB', (1280, 720), color=(8, 8, 14))
        draw = ImageDraw.Draw(img, 'RGBA')

        # Background subtle radial glow
        cx, cy = 640, 320
        for r in range(300, 0, -5):
            alpha = int(12 * (r / 300))
            color = (255, 34, 51) if end_prob >= 60 else (68, 136, 255) if end_prob >= 30 else (34, 204, 102)
            draw.ellipse(
                [cx - r, cy - r, cx + r, cy + r],
                fill=(color[0], color[1], color[2], alpha)
            )

        # Number
        num_text = f"{current:.1f}%"
        bbox = draw.textbbox((0, 0), num_text, font=font_num)
        nw = bbox[2] - bbox[0]
        draw.text(((1280 - nw) // 2, 260), num_text, fill=(255, 255, 255, 240), font=font_num)

        # Label
        label = "发生概率"
        bbox2 = draw.textbbox((0, 0), label, font=font_label)
        lw = bbox2[2] - bbox2[0]
        draw.text(((1280 - lw) // 2, 350), label, fill=(150, 150, 170, 200), font=font_label)

        # Topic name at top
        bbox3 = draw.textbbox((0, 0), topic_name, font=font_small)
        tw = bbox3[2] - bbox3[0]
        draw.text(((1280 - tw) // 2, 200), topic_name, fill=(100, 100, 120, 180), font=font_small)

        # Direction indicator
        diff = end_prob - start_prob
        if abs(diff) > 0.5:
            arrow = "▲" if diff > 0 else "▼"
            diff_text = f"{arrow} {abs(diff):.1f}%"
            color = (255, 68, 68, 220) if diff > 0 else (34, 204, 102, 220)
            bbox4 = draw.textbbox((0, 0), diff_text, font=font_label)
            dw = bbox4[2] - bbox4[0]
            # Only show after counting finishes (last 30%)
            if progress > 0.7:
                alpha_mult = min(1.0, (progress - 0.7) / 0.3)
                c = (color[0], color[1], color[2], int(color[3] * alpha_mult))
                draw.text(((1280 - dw) // 2, 395), diff_text, fill=c, font=font_label)

        frames.append(img)

    return frames


# ════════════════════════════════════════
# Text overlay on images
# ════════════════════════════════════════

def _overlay_text_centered(img: Image.Image, text: str):
    """Draw text centered on image (for title/conclusion scenes)."""
    draw = ImageDraw.Draw(img, 'RGBA')
    w, h = img.size

    # Full-screen dark overlay
    draw.rectangle([(0, 0), (w, h)], fill=(8, 8, 14, 160))

    lines = [l for l in text.split('\n') if l.strip()]
    if not lines:
        return

    font_title = _get_cn_font(42)
    font_body = _get_cn_font(24)

    # Calculate total height
    line_data = []
    total_h = 0
    for i, line in enumerate(lines):
        f = font_title if i == 0 else font_body
        bbox = draw.textbbox((0, 0), line, font=f)
        lw = bbox[2] - bbox[0]
        lh = bbox[3] - bbox[1]
        line_data.append((line, f, lw, lh))
        total_h += lh + 18

    # Center vertically
    y = (h - total_h) // 2

    for line, f, lw, lh in line_data:
        x = (w - lw) // 2
        # Glow shadow
        draw.text((x + 2, y + 2), line, fill=(0, 0, 0, 200), font=f)
        # Main text
        is_title = line_data.index((line, f, lw, lh)) == 0
        color = (255, 255, 255, 250) if is_title else (200, 200, 220, 220)
        draw.text((x, y), line, fill=color, font=f)
        y += lh + 18

    # Decorative line under title
    if len(line_data) > 0:
        title_lw = line_data[0][2]
        title_y = (h - total_h) // 2 + line_data[0][3] + 10
        line_x = (w - title_lw) // 2
        draw.line(
            [(line_x, title_y), (line_x + title_lw, title_y)],
            fill=(255, 34, 51, 150), width=2
        )


def _overlay_text_bottom(img: Image.Image, text: str):
    """Draw text at bottom with gradient background (for body scenes)."""
    draw = ImageDraw.Draw(img, 'RGBA')
    w, h = img.size

    lines = [l for l in text.split('\n') if l.strip()]
    if not lines:
        return

    font_title = _get_cn_font(36)
    font_body = _get_cn_font(22)

    # Calculate text block height
    total_h = 0
    line_data = []
    for i, line in enumerate(lines):
        f = font_title if i == 0 else font_body
        bbox = draw.textbbox((0, 0), line, font=f)
        lw = bbox[2] - bbox[0]
        lh = bbox[3] - bbox[1]
        line_data.append((line, f, lw, lh))
        total_h += lh + 12

    # Draw semi-transparent background at bottom
    bg_top = h - total_h - 60
    draw.rectangle([(0, bg_top), (w, h)], fill=(8, 8, 14, 200))

    # Gradient fade above background
    for y_offset in range(50):
        alpha = int(200 * (y_offset / 50))
        draw.rectangle(
            [(0, bg_top - 50 + y_offset), (w, bg_top - 49 + y_offset)],
            fill=(8, 8, 14, alpha)
        )

    # Draw text
    y = bg_top + 20
    for idx, (line, f, lw, lh) in enumerate(line_data):
        x = (w - lw) // 2
        draw.text((x + 1, y + 1), line, fill=(0, 0, 0, 180), font=f)
        color = (255, 255, 255, 240) if idx == 0 else (200, 200, 220, 220)
        draw.text((x, y), line, fill=color, font=f)
        y += lh + 12


# ════════════════════════════════════════
# Scene building (AI + fallback)
# ════════════════════════════════════════

SCENE_SYSTEM = """你是一名军事情报可视化导演。根据预测分析数据，生成8-10个视频场景。

严格按以下 JSON 格式输出（不要有其他文字）：
[
  {
    "prompt_en": "English scene description for AI image generation (cinematic, specific, visual details, 4k, dramatic lighting)",
    "overlay_zh": "中文字幕（两到三行，第一行标题，后面是关键内容，共60字以内）",
    "duration": 6,
    "scene_type": "title"
  }
]

【scene_type 取值】
- "title": 标题页（文字居中，全屏暗化）
- "conclusion": 结论页（文字居中，全屏暗化）
- "prob_change": 概率变化页（将用数字动画替代）
- "body": 常规内容页（文字在底部）

【场景顺序要求】必须按以下顺序生成：
1. [title] 标题页：系统名称+议题名称+分析时间范围
2. [body] 态势总览：当前概率评估+一句话核心判断
3. [prob_change] 概率变化：概率从多少变到多少，变化原因
4. [body] 关键信号1：最重要的信号+它为什么重要
5. [body] 关键信号2：第二重要的信号+影响分析
6. [body] 最可能情景：概率最高的情景+详细描述（触发条件、时间窗口）
7. [body] 第二可能情景：概率第二的情景+关键区别
8. [body] 关键转折点：如果X发生→概率如何变化
9. [body] 行动建议：给决策者的核心建议
10. [conclusion] 结论页：一句话核心判断+置信度百分比

【画面要求】
- prompt_en 必须是英文，描述具体的视觉画面
- 每个场景的画面必须不同，不能重复使用同一类型的画面
- 画面要匹配内容：信号用卫星/监控画面，情景用军事行动画面，结论用全景/战略地图
- 包含具体视觉细节：武器型号、地理位置、天气/光线、人物动作
- 风格关键词必须包含：cinematic, 4k, dramatic lighting, photorealistic"""


def _build_scenes(topic_name, keywords, signals, prob_history, predictions):
    """Use AI to generate scene descriptions from topic data."""
    from agent.engine import _call_model, _parse_json

    # Build rich context for AI
    context_parts = [f"议题：{topic_name}", f"关键词：{', '.join(keywords)}"]

    if prob_history:
        latest = prob_history[-1]
        context_parts.append(f"当前概率：{latest.get('probability', '?')}%")
        context_parts.append(f"趋势分析：{latest.get('reasoning', '')[:300]}")
        if len(prob_history) > 1:
            first = prob_history[0]
            context_parts.append(f"概率变化：从{first.get('probability','?')}%变化到{latest.get('probability','?')}%")

    if signals:
        recent = signals[-8:]
        signal_text = "\n".join([f"- {s.get('title', '')}（{s.get('discovered_at','')[:10]}）" for s in recent])
        context_parts.append(f"发现的信号（共{len(signals)}条，最近{len(recent)}条）：\n{signal_text}")

    if predictions:
        report = predictions[0].get("report", {})
        if isinstance(report, str):
            try:
                report = json.loads(report)
            except Exception:
                report = {}
        if report.get("scenarios"):
            scenario_text = "\n".join([
                f"- {s.get('name','')}: {s.get('probability',0)}% — {s.get('description','')[:80]}"
                for s in report["scenarios"][:4]
            ])
            context_parts.append(f"情景预测：\n{scenario_text}")
        if report.get("summary"):
            context_parts.append(f"核心判断：{report['summary'][:200]}")
        if report.get("most_likely"):
            context_parts.append(f"最可能发生：{report['most_likely'][:200]}")
        if report.get("turning_points"):
            tp_text = "\n".join([f"- {tp[:80]}" for tp in report["turning_points"][:3]])
            context_parts.append(f"关键转折点：\n{tp_text}")
        if report.get("recommendations"):
            rec_text = "\n".join([f"- {r[:60]}" for r in report["recommendations"][:3]])
            context_parts.append(f"行动建议：\n{rec_text}")
        if report.get("confidence"):
            context_parts.append(f"系统置信度：{int(report['confidence']*100) if report['confidence'] <= 1 else report['confidence']}%")

    user_prompt = "\n\n".join(context_parts) + "\n\n请根据以上数据生成8-10个视频场景。"

    try:
        raw = _call_model(SCENE_SYSTEM, user_prompt, "deepseek")
        scenes_data = _parse_json(raw, [])

        if isinstance(scenes_data, list) and len(scenes_data) >= 3:
            scenes = []
            for s in scenes_data:
                scenes.append({
                    "prompt": s.get("prompt_en", "cinematic military scene, 4k"),
                    "overlay_text": s.get("overlay_zh", topic_name),
                    "duration": s.get("duration", 6),
                    "scene_type": s.get("scene_type", "body"),
                })
            logger.info(f"AI generated {len(scenes)} scene descriptions")
            return scenes
    except Exception as e:
        logger.error(f"AI scene generation failed: {e}")

    # Fallback: manual scenes
    logger.info("Using fallback scene descriptions")
    kw_str = " ".join(keywords[:3])
    prob_text = f"概率：{prob_history[-1].get('probability', '?')}%" if prob_history else "评估中"
    return [
        {"prompt": f"cinematic aerial view of {kw_str}, dramatic dark atmosphere, 4k photorealistic", "overlay_text": f"峥嵘空间智能决策系统\n{topic_name}", "duration": 6, "scene_type": "title"},
        {"prompt": f"military command center with holographic screens showing world map, dark blue lighting, 4k cinematic", "overlay_text": f"态势总览\n{prob_text}", "duration": 6, "scene_type": "body"},
        {"prompt": f"digital data streams and probability charts on dark screens, cyberpunk military style, 4k", "overlay_text": f"概率变化追踪\n持续监控中", "duration": 6, "scene_type": "prob_change"},
        {"prompt": f"satellite surveillance imagery of {kw_str}, high altitude reconnaissance, dark cinematic 4k", "overlay_text": f"关键信号监测\n系统自动扫描", "duration": 6, "scene_type": "body"},
        {"prompt": f"intelligence analyst reviewing documents in dark room, screens glowing, {kw_str}, cinematic 4k", "overlay_text": f"信号分析\n多源情报融合", "duration": 6, "scene_type": "body"},
        {"prompt": f"military strategic planning table with holographic map projection, futuristic dark room, 4k", "overlay_text": f"情景推演\n多模型对辩分析", "duration": 6, "scene_type": "body"},
        {"prompt": f"geopolitical world map with highlighted conflict zones, dark dramatic lighting, 4k photorealistic", "overlay_text": f"关键转折点\n条件性预警", "duration": 5, "scene_type": "body"},
        {"prompt": f"dramatic naval fleet formation at golden hour, {kw_str}, epic cinematic wide angle 4k", "overlay_text": f"核心判断\n系统预测完成", "duration": 6, "scene_type": "conclusion"},
    ]


# ════════════════════════════════════════
# FAL.ai image generation
# ════════════════════════════════════════

def _generate_fal_image(fal_client, prompt: str, index: int) -> str:
    """Generate an image using FAL.ai. Returns path to PNG."""
    models = [
        ("fal-ai/flux/schnell", {"prompt": prompt, "image_size": "landscape_16_9"}),
        ("fal-ai/fast-sdxl", {"prompt": prompt, "image_size": {"width": 1280, "height": 720}}),
    ]

    image_url = None
    for model_id, args in models:
        try:
            logger.info(f"    Trying {model_id}...")
            result = fal_client.subscribe(model_id, arguments=args)

            if isinstance(result, dict):
                images = result.get("images", [])
                if images:
                    img = images[0]
                    image_url = img.get("url") if isinstance(img, dict) else img

            if image_url:
                logger.info(f"    Image generated with {model_id}")
                break
        except Exception as e:
            logger.warning(f"    {model_id} failed: {e}")
            continue

    if not image_url:
        raise Exception("All FAL image models failed")

    # Download image
    img_path = str(VIDEO_DIR / f"fal_img_{index}_{int(time.time())}.png")
    urllib.request.urlretrieve(image_url, img_path)
    return img_path


def _create_text_frame(text: str, index: int) -> str:
    """Create a fallback image with text (when FAL fails)."""
    img = Image.new('RGB', (1280, 720), color=(8, 8, 14))
    _overlay_text_centered(img, text)
    frame_path = str(VIDEO_DIR / f"frame_{index}_{int(time.time())}.png")
    img.save(frame_path)
    return frame_path


# ════════════════════════════════════════
# Scene → clip builder
# ════════════════════════════════════════

def _make_scene_clip(item: dict, index: int, total_scenes: int):
    """
    Create a video clip from an image with:
    - Varied Ken Burns motion (assigned by index)
    - Centered text for title/conclusion, bottom text for body
    """
    from moviepy import ImageClip

    duration = item.get("duration", 5)
    text = item.get("text", "")
    scene_type = item.get("scene_type", "body")
    img_path = item["path"]

    # Load image slightly oversize (10% headroom for pan/zoom)
    img = Image.open(img_path).convert("RGB").resize((1408, 792), Image.BILINEAR)

    # Apply text overlay based on scene type
    if scene_type in ("title", "conclusion"):
        _overlay_text_centered(img, text)
    else:
        _overlay_text_bottom(img, text)

    # Save composited frame
    comp_path = str(VIDEO_DIR / f"comp_{index}_{int(time.time())}.png")
    img.save(comp_path)

    # Assign motion type (cycle through, but title=zoom_in, conclusion=zoom_out)
    if scene_type == "title":
        motion = "zoom_in"
    elif scene_type == "conclusion":
        motion = "zoom_out"
    else:
        body_motions = ["zoom_in", "pan_left", "zoom_in_right", "pan_right", "zoom_out", "pan_up", "zoom_in_left"]
        motion = body_motions[index % len(body_motions)]

    # Build clip with motion
    base_frame = np.array(img)
    clip = ImageClip(comp_path).with_duration(duration)

    def motion_effect(get_frame, t):
        return _apply_motion(base_frame, t, duration, motion)

    clip = clip.transform(motion_effect)
    return clip


def _make_prob_clip(topic_name: str, start_prob: float, end_prob: float, duration: int = 6):
    """Create an animated probability counter clip."""
    from moviepy import ImageSequenceClip

    fps = 12  # low fps for animation frames (PIL rendering is slow)
    frames = _create_prob_animation_frames(start_prob, end_prob, topic_name, duration, fps)

    # Convert PIL images to numpy arrays
    frame_arrays = [np.array(f) for f in frames]

    clip = ImageSequenceClip(frame_arrays, fps=fps)
    return clip


# ════════════════════════════════════════
# Main composition
# ════════════════════════════════════════

def _compose_video(clip_data: list, output_path: str, topic_name: str = "",
                   prob_history: list = None):
    """
    Compose multiple scene clips into one video with:
    - Crossfade transitions (0.8s) via CrossFadeIn/CrossFadeOut effects
    - Ambient BGM
    """
    from moviepy import ImageClip, CompositeVideoClip, AudioFileClip
    from moviepy.video.fx import CrossFadeIn, CrossFadeOut

    crossfade_dur = 0.8
    positioned_clips = []
    total_scenes = len(clip_data)
    current_start = 0.0

    for i, item in enumerate(clip_data):
        try:
            scene_type = item.get("scene_type", "body")

            # Probability animation scene
            if scene_type == "prob_change" and prob_history and len(prob_history) > 1:
                start_p = prob_history[0].get("probability", 20)
                end_p = prob_history[-1].get("probability", 20)
                clip = _make_prob_clip(topic_name, start_p, end_p, item.get("duration", 6))
            else:
                clip = _make_scene_clip(item, i, total_scenes)

            # Apply crossfade effects
            effects = []
            if i > 0:
                effects.append(CrossFadeIn(crossfade_dur))
            if i < total_scenes - 1:
                effects.append(CrossFadeOut(crossfade_dur))
            if effects:
                clip = clip.with_effects(effects)

            # Position clip on timeline
            clip = clip.with_start(current_start)
            positioned_clips.append(clip)

            # Next clip starts before this one ends (overlap = crossfade)
            current_start += clip.duration - crossfade_dur

        except Exception as e:
            logger.error(f"Failed to process clip {i}: {e}")
            fb_path = _create_text_frame(item.get("text", ""), 100 + i)
            fb_clip = ImageClip(fb_path).with_duration(item.get("duration", 5))
            fb_clip = fb_clip.resized((1280, 720))
            if i > 0:
                fb_clip = fb_clip.with_effects([CrossFadeIn(crossfade_dur)])
            if i < total_scenes - 1:
                fb_clip = fb_clip.with_effects([CrossFadeOut(crossfade_dur)])
            fb_clip = fb_clip.with_start(current_start)
            positioned_clips.append(fb_clip)
            current_start += fb_clip.duration - crossfade_dur

    if not positioned_clips:
        raise Exception("No clips to compose")

    # Composite all clips (overlapping clips create crossfade)
    final = CompositeVideoClip(positioned_clips)

    # Generate and attach BGM
    try:
        total_duration = final.duration
        bgm_path = _generate_ambient_bgm(total_duration)
        bgm_audio = AudioFileClip(bgm_path)
        if bgm_audio.duration > total_duration:
            bgm_audio = bgm_audio.subclipped(0, total_duration)
        final = final.with_audio(bgm_audio)
        logger.info("BGM attached successfully")
    except Exception as e:
        logger.warning(f"BGM generation failed (video will be silent): {e}")

    from config import VIDEO_FPS, VIDEO_BITRATE, VIDEO_PRESET
    final.write_videofile(output_path, codec='libx264', fps=VIDEO_FPS, audio=True,
                          audio_codec='aac',
                          preset=VIDEO_PRESET, bitrate=VIDEO_BITRATE, logger=None)

    for c in positioned_clips:
        c.close()
    final.close()


# ════════════════════════════════════════
# Public API
# ════════════════════════════════════════

def generate_video(topic: dict, signals: list, prob_history: list, predictions: list) -> str:
    """
    Generate a prediction video for a topic.
    Returns path to the output MP4 file.
    """
    import fal_client

    # Ensure FAL_KEY is set in environment for fal_client authentication
    fal_key = os.environ.get("FAL_KEY", "")
    if not fal_key:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
        fal_key = os.environ.get("FAL_KEY", "")
    if fal_key:
        os.environ["FAL_KEY"] = fal_key
    else:
        logger.warning("FAL_KEY not configured, images will use text-only fallback")

    topic_name = topic.get("name", "分析报告")
    keywords = topic.get("keywords", [])

    # Build scenes from topic data
    scenes = _build_scenes(topic_name, keywords, signals, prob_history, predictions)
    logger.info(f"Generated {len(scenes)} scenes for video")

    # Generate images via FAL.ai
    clip_paths = []
    for i, scene in enumerate(scenes):
        # Skip image gen for prob_change scenes (they're fully generated)
        if scene.get("scene_type") == "prob_change":
            clip_paths.append({
                "text": scene["overlay_text"],
                "duration": scene.get("duration", 6),
                "scene_type": "prob_change",
                "path": _create_text_frame(scene["overlay_text"], i),  # placeholder
            })
            continue

        logger.info(f"  Generating scene {i+1}/{len(scenes)}: {scene['prompt'][:50]}...")
        try:
            img_path = _generate_fal_image(fal_client, scene["prompt"], i)
            clip_paths.append({
                "path": img_path,
                "text": scene["overlay_text"],
                "duration": scene.get("duration", 5),
                "scene_type": scene.get("scene_type", "body"),
            })
        except Exception as e:
            logger.error(f"  FAL generation failed for scene {i+1}: {e}")
            clip_path = _create_text_frame(scene["overlay_text"], i)
            clip_paths.append({
                "path": clip_path,
                "text": scene["overlay_text"],
                "duration": scene.get("duration", 5),
                "scene_type": scene.get("scene_type", "body"),
            })

    if not clip_paths:
        raise Exception("No clips generated")

    # Compose final video
    output_path = str(VIDEO_DIR / f"video_{topic.get('id', 0)}_{int(time.time())}.mp4")
    _compose_video(clip_paths, output_path, topic_name=topic_name, prob_history=prob_history)
    logger.info(f"Video saved: {output_path}")

    # Clean up temp files (comp_*, frame_*, bgm_*, fal_img_*)
    for pattern in ("comp_*.png", "frame_*.png", "bgm_*.wav", "fal_img_*.png"):
        for f in VIDEO_DIR.glob(pattern):
            try:
                f.unlink()
            except Exception:
                pass

    return output_path
