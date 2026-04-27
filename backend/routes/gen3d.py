"""3D model generation API via FAL.ai."""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
import os
import base64
import fal_client

router = APIRouter(tags=["3d"])

FAL_KEY = os.environ.get("FAL_KEY", "")

MODEL_IDS = {
    "trellis": "fal-ai/trellis",
    "triposg": "fal-ai/triposg",
}

MODEL_OUTPUT_KEY = {
    "trellis": lambda r: r["model_mesh"]["url"],
    "triposg": lambda r: r["model_file"]["url"],
}

QUALITY_PARAMS = {
    "fast":     {"ss_sampling_steps": 12, "slat_sampling_steps": 12, "texture_size": 1024},
    "balanced": {"ss_sampling_steps": 16, "slat_sampling_steps": 16, "texture_size": 1024},
    "high":     {"ss_sampling_steps": 20, "slat_sampling_steps": 20, "texture_size": 2048},
}


@router.post("/generate3d")
async def generate3d(file: UploadFile = File(...), model: str = Form("trellis"), quality: str = Form("balanced")):
    if not FAL_KEY:
        raise HTTPException(status_code=500, detail="FAL_KEY not configured")

    os.environ["FAL_KEY"] = FAL_KEY

    if model not in MODEL_IDS:
        raise HTTPException(status_code=400, detail=f"Unknown model: {model}")

    data = await file.read()
    image_url = await fal_client.upload_async(data, file.content_type or "image/png")

    arguments = {"image_url": image_url}
    if model == "trellis":
        arguments.update({
            "ss_guidance_strength": 8.0,
            "slat_guidance_strength": 4.0,
            "mesh_simplify": 0.95,
            "enable_pbr": True,
        })
        arguments.update(QUALITY_PARAMS.get(quality, QUALITY_PARAMS["balanced"]))

    result = await fal_client.subscribe_async(
        MODEL_IDS[model],
        arguments=arguments,
    )

    model_url = MODEL_OUTPUT_KEY[model](result)
    return {"model_url": model_url}


# ═══════════════════════════════════════
# 深度估算（场地 3D 沙盘用）
# ═══════════════════════════════════════

class DepthRequest(BaseModel):
    image: str  # base64 data URL


@router.post("/depth")
async def estimate_depth(req: DepthRequest):
    if not FAL_KEY:
        raise HTTPException(status_code=500, detail="FAL_KEY not configured")

    os.environ["FAL_KEY"] = FAL_KEY

    # 去掉 data:image/... 前缀
    image_b64 = req.image
    if "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]

    # 上传图片到 fal
    image_bytes = base64.b64decode(image_b64)
    image_url = await fal_client.upload_async(image_bytes, "image/jpeg")

    # 调用深度估算模型
    result = await fal_client.subscribe_async(
        "fal-ai/imageutils/depth",
        arguments={"image_url": image_url},
    )

    depth_url = result.get("image", {}).get("url", "")
    if not depth_url:
        raise HTTPException(status_code=500, detail="深度估算失败")

    return {"depth_url": depth_url}


# ═══════════════════════════════════════
# 文生3D（Text → Image → 3D）
# ═══════════════════════════════════════

class TextTo3DImageRequest(BaseModel):
    prompt: str


class TextTo3DGenerateRequest(BaseModel):
    image_url: str
    model: str = "trellis"


@router.post("/text-to-3d/image")
async def text_to_3d_image(req: TextTo3DImageRequest):
    """Step 1: Text → Image using FAL.ai Flux."""
    if not FAL_KEY:
        raise HTTPException(status_code=500, detail="FAL_KEY not configured")
    os.environ["FAL_KEY"] = FAL_KEY

    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="描述不能为空")

    # Enhance prompt for better 3D-ready images
    # Keep original description as the dominant subject
    enhanced = f"A highly detailed 3D model of {req.prompt}, isometric view, clean white background, studio lighting, architectural reference, photorealistic, 4k, no text"

    try:
        result = await fal_client.subscribe_async(
            "fal-ai/flux/schnell",
            arguments={"prompt": enhanced, "image_size": "square"},
        )
        images = result.get("images", [])
        if not images:
            raise HTTPException(status_code=500, detail="图片生成失败")
        image_url = images[0].get("url") if isinstance(images[0], dict) else images[0]
        return {"image_url": image_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"图片生成失败: {str(e)}")


@router.post("/text-to-3d/generate")
async def text_to_3d_generate(req: TextTo3DGenerateRequest):
    """Step 2: Image → 3D model using FAL.ai TRELLIS/TripoSG."""
    if not FAL_KEY:
        raise HTTPException(status_code=500, detail="FAL_KEY not configured")
    os.environ["FAL_KEY"] = FAL_KEY

    if req.model not in MODEL_IDS:
        raise HTTPException(status_code=400, detail=f"Unknown model: {req.model}")

    arguments = {"image_url": req.image_url}
    if req.model == "trellis":
        arguments.update({
            "ss_guidance_strength": 8.0,
            "slat_guidance_strength": 4.0,
            "mesh_simplify": 0.95,
            "enable_pbr": True,
            "ss_sampling_steps": 16,
            "slat_sampling_steps": 16,
            "texture_size": 1024,
        })

    try:
        result = await fal_client.subscribe_async(
            MODEL_IDS[req.model],
            arguments=arguments,
        )
        model_url = MODEL_OUTPUT_KEY[req.model](result)
        return {"model_url": model_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"3D生成失败: {str(e)}")
