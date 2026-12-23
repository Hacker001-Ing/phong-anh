"""Khử nhiễu trên ảnh RGB uint8, so sánh cùng một vùng ảnh."""

import cv2
import numpy as np


def restore_image(image, noise_sigma=0, strength=10, clean=None, seed=42):
    """Đặt noise_sigma > 0 để kiểm thử với ảnh sạch và nhiễu tự tạo."""
    if noise_sigma < 0 or strength <= 0:
        raise ValueError("Mức nhiễu phải từ 0 trở lên và mức lọc phải dương.")
    if clean is not None and (clean.shape != image.shape or noise_sigma > 0):
        raise ValueError("Ảnh sạch cần cùng kích thước và chỉ dùng với nhiễu có sẵn.")

    noisy = image
    if noise_sigma > 0:
        clean = image
        rng = np.random.default_rng(seed)
        noise = rng.normal(0, noise_sigma, size=image.shape)
        noisy = np.clip(image + noise, 0, 255).astype(np.uint8)

    gaussian = cv2.GaussianBlur(noisy, (5, 5), sigmaX=1.2)
    bgr = cv2.cvtColor(noisy, cv2.COLOR_RGB2BGR)
    filtered = cv2.fastNlMeansDenoisingColored(bgr, None, strength, strength, 7, 21)
    restored = cv2.cvtColor(filtered, cv2.COLOR_BGR2RGB)
    outputs = {"input": noisy, "gaussian": gaussian, "restored": restored}

    scores = {}
    if clean is not None:
        for name, img in list(outputs.items()):
            scores[name] = round(cv2.PSNR(clean, img), 2)
            outputs["diff_" + name] = cv2.absdiff(clean, img)
        outputs["clean"] = clean
    return outputs, scores


def compare_crop(outputs, box):
    """box chứa x, y, chiều rộng và chiều cao tính bằng pixel."""
    x, y, width, height = box
    h, w = outputs["input"].shape[:2]
    if min(x, y) < 0 or min(width, height) < 1 or x + width > w or y + height > h:
        raise ValueError("Vùng cắt phải nằm trong ảnh.")
    names = ["input", "gaussian", "restored"]
    if "clean" in outputs:
        names.insert(0, "clean")
    return np.hstack([outputs[name][y:y + height, x:x + width] for name in names])
