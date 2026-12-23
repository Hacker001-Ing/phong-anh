"""Tìm cảnh bằng câu tiếng Anh và xuất/đọc lại bộ sưu tập."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import json

import numpy as np
import torch
from PIL import Image


@lru_cache(maxsize=1)
def load_clip():
    from transformers import CLIPModel, CLIPProcessor

    local = Path(__file__).resolve().parents[1] / "models" / "clip"
    source = local if local.is_dir() else "openai/clip-vit-base-patch32"
    try:
        processor = CLIPProcessor.from_pretrained(source, use_fast=False)
        model = CLIPModel.from_pretrained(source).eval()
    except (OSError, ValueError, RuntimeError) as error:
        raise RuntimeError("Không nạp được CLIP. Kiểm tra mạng hoặc models/clip theo README.") from error
    return processor, model


def search_photo(scene):
    """Ảnh qua bước 3 dùng bản phục hồi. Ảnh thêm ở bước 4 dùng bản tải lên."""
    return scene["original"] if "original" in scene else scene["restored"]


@torch.inference_mode()
def build_index(scenes):
    """Tạo một vector cho mỗi ảnh trong bộ sưu tập."""
    if not scenes:
        raise ValueError("Hãy thêm ảnh vào bộ sưu tập.")
    processor, model = load_clip()
    images = [Image.fromarray(search_photo(scene)) for scene in scenes]
    inputs = processor(images=images, return_tensors="pt")
    vectors = model.get_image_features(**inputs)
    return torch.nn.functional.normalize(vectors, dim=1).cpu().numpy()


@torch.inference_mode()
def search_images(query, index):
    """Trả danh sách (vị trí trong scenes, điểm cosine) từ cao đến thấp."""
    if not query.strip():
        raise ValueError("Hãy nhập một câu mô tả bằng tiếng Anh.")
    processor, model = load_clip()
    inputs = processor(text=[query.strip()], return_tensors="pt", truncation=True, max_length=77)
    text = model.get_text_features(**inputs)
    query_vector = torch.nn.functional.normalize(text, dim=1)[0].cpu().numpy()
    scores = index @ query_vector
    return [(int(i), float(scores[i])) for i in np.argsort(-scores)]


def export_collection(scenes):
    """Trả bytes ZIP để ghi xuống đĩa hoặc dùng với nút tải xuống."""
    if not scenes:
        raise ValueError("Bộ sưu tập trống.")
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        names = [scene["name"] for scene in scenes]
        archive.writestr("scenes.json", json.dumps(names, ensure_ascii=False))
        for i, scene in enumerate(scenes):
            kinds = ("original",) if "original" in scene else ("restored", "effect")
            for kind in kinds:
                with archive.open(f"{i}/{kind}.png", "w") as file:
                    Image.fromarray(scene[kind]).save(file, format="PNG")
    return buffer.getvalue()


def read_collection(data):
    """Đọc trong bộ nhớ. Gọi build_index sau khi nhập lại bộ sưu tập."""
    scenes = []
    pixels = 0
    try:
        with ZipFile(BytesIO(data)) as archive:
            # Giới hạn cả kích thước ZIP sau giải nén và số pixel trong bộ nhớ.
            if sum(f.file_size for f in archive.infolist()) > 128 * 1024 * 1024:
                raise ValueError("Bộ sưu tập quá lớn.")
            if archive.getinfo("scenes.json").file_size > 1024 * 1024:
                raise ValueError("Danh sách cảnh quá lớn.")
            names = json.loads(archive.read("scenes.json"))
            if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
                raise ValueError("Danh sách cảnh không hợp lệ.")
            files = set(archive.namelist())
            for i, name in enumerate(names):
                scene = {"name": name}
                kinds = ("original",) if f"{i}/original.png" in files else ("restored", "effect")
                for kind in kinds:
                    contents = archive.read(f"{i}/{kind}.png")
                    with Image.open(BytesIO(contents)) as image:
                        pixels += image.width * image.height
                        if image.format != "PNG" or pixels > 64000000:
                            raise ValueError("Kích thước hoặc định dạng ảnh không hợp lệ.")
                        scene[kind] = np.array(image.convert("RGB"))
                if "effect" in scene and scene["restored"].shape != scene["effect"].shape:
                    raise ValueError("Hai phiên bản ảnh cần cùng kích thước.")
                scenes.append(scene)
    except (BadZipFile, KeyError, ValueError, OSError, RuntimeError, Image.DecompressionBombError) as error:
        raise ValueError("Chọn đúng tệp ZIP bộ sưu tập do chương trình xuất.") from error
    return scenes
