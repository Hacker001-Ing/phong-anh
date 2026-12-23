"""Ước lượng gần–xa và làm mờ hậu cảnh."""

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation


@lru_cache(maxsize=1)
def load_depth_model():
    local = Path(__file__).resolve().parents[1] / "models" / "depth"
    source = local if local.is_dir() else "depth-anything/Depth-Anything-V2-Small-hf"
    try:
        processor = AutoImageProcessor.from_pretrained(source, use_fast=False)
        model = AutoModelForDepthEstimation.from_pretrained(source).eval()
    except (OSError, ValueError, RuntimeError) as error:
        raise RuntimeError("Không nạp được Depth Anything. Kiểm tra mạng hoặc models/depth theo README.") from error
    return processor, model


@torch.inference_mode()
def estimate_depth(image):
    processor, model = load_depth_model()
    inputs = processor(images=Image.fromarray(image), return_tensors="pt")
    raw = model(**inputs).predicted_depth[0].cpu().numpy()
    height, width = image.shape[:2]
    raw = cv2.resize(raw, (width, height), interpolation=cv2.INTER_CUBIC)
    # Với mô hình này, giá trị lớn hơn biểu thị vùng gần hơn.
    spread = raw.max() - raw.min()
    if not np.isfinite(spread) or spread < 1e-6:
        raise ValueError("Khó phân biệt gần và xa. Thử ảnh có chủ thể rõ hơn.")
    return (raw - raw.min()) / spread


def apply_effect(image, depth, blur=9, threshold=0.36, softness=0.12):
    """Tái sử dụng depth khi kéo thanh độ mờ. Alpha = 1 giữ nguyên ảnh rõ."""
    if depth.shape != image.shape[:2]:
        raise ValueError("Bản đồ độ sâu cần cùng kích thước với ảnh.")
    if not 0 <= threshold <= 1 or not 0 < softness <= 1 or not 0 <= blur <= 50:
        raise ValueError("Chọn ngưỡng 0–1, độ mềm trên 0 đến 1 và mức mờ 0–50.")

    alpha = np.clip((depth - threshold) / softness + 0.5, 0, 1)
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 1.5)
    selected = (alpha >= 0.5).astype(np.uint8)
    edges = cv2.morphologyEx(selected, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    outline = image.copy()
    outline[edges > 0] = [255, 95, 25]

    result = image.copy()
    if blur > 0:
        # Chỉ lấy màu nền khi làm mờ để hạn chế quầng đen quanh chủ thể.
        background = 1 - alpha
        colors = cv2.GaussianBlur(image * background[:, :, None], (0, 0), blur)
        weights = cv2.GaussianBlur(background, (0, 0), blur)
        blurred = colors / np.maximum(weights[:, :, None], 1e-6)
        a = alpha[:, :, None]
        mixed = a * image + (1 - a) * blurred
        result = np.clip(np.rint(mixed), 0, 255).astype(np.uint8)
    return {"mask": np.uint8(alpha * 255), "outline": outline, "effect": result}
