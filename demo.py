"""Chạy thử từ terminal. Xem các lệnh mẫu trong README.md."""

import argparse
from datetime import datetime
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from processing.image_io import read_photo
from processing.stitching import stitch_images
from processing.restoration import restore_image, compare_crop
from processing.depth import estimate_depth, apply_effect
from processing.search import build_index, search_images, export_collection, read_collection


ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "assets" / "images"
QUERIES = ["a black water bottle on a table", "a black backpack on a blue stool",
           "a pair of blue sneakers"]


def save_images(folder, images, extension="png"):
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in images.items():
        Image.fromarray(image).save(folder / f"{name}.{extension}", quality=94)


def process_scene(name, paths, folder, args):
    print(f"[1/4] Căn ảnh {name}")
    run = folder / name
    run.mkdir(parents=True, exist_ok=True)
    images = [read_photo(path, sample=not args.images) for path in paths]
    stitched = stitch_images(images)
    stats = {"status": stitched["status"], "reason": stitched["reason"], "pairs": []}
    for i, pair in enumerate(stitched["pairs"], start=2):
        save_images(run / f"pair_1_{i}", pair["views"], "jpg")
        stats["pairs"].append({key: pair[key] for key in ("raw", "filtered", "inliers")})
    print(stats)
    image = stitched["image"]
    if stitched["status"] == "rejected":
        if not args.reference:
            raise ValueError(stitched["reason"] + " Thêm --reference để dùng ảnh đầu.")
        image = images[0]
        stats["fallback"] = "reference"
    elif stitched["status"] == "accepted":
        save_images(run, {"canvas": stitched["canvas"], "valid_mask": stitched["valid_mask"]})
    save_images(run, {"source": image})

    print("[2/4] Khử nhiễu Gaussian và so sánh cùng một vùng")
    sigma = args.noise
    if sigma is None:
        sigma = 20 if name == "binh" else 0
    outputs, scores = restore_image(image, noise_sigma=sigma)
    restored = outputs["restored"]
    height, width = image.shape[:2]
    if name == "binh":
        box = (475, 685, 270, 185)  # Logo trắng và chữ đen trên bàn.
    else:
        box = (width // 3, height // 3, max(1, width // 3), max(1, height // 3))
    outputs["crop"] = compare_crop(outputs, box)
    save_images(run, outputs)
    stats.update(noise_sigma=sigma, crop=box, psnr_db=scores)
    print("PSNR (dB)", scores)

    print("[3/4] Ước lượng độ sâu và làm mờ nền")
    depth = estimate_depth(restored)
    effect = apply_effect(restored, depth, blur=args.blur)
    save_images(run, {"depth": np.uint8(depth * 255), **effect})
    stats["blur"] = args.blur
    if name == "binh":
        more = apply_effect(restored, depth, blur=16)
        save_images(run, {"effect_16": more["effect"]})
    (run / "summary.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"name": name, "restored": restored, "effect": effect["effect"]}


def run_demo(args):
    folder = args.output
    folder.mkdir(parents=True, exist_ok=True)
    if args.collection:
        scenes = read_collection(args.collection.read_bytes())
    else:
        if args.images:
            groups = {"scene": args.images}
        else:
            groups = {"binh": [SAMPLES / "binh_01.webp", SAMPLES / "binh_02.webp"],
                      "ba_lo": [SAMPLES / "ba_lo.webp"], "giay": [SAMPLES / "giay.webp"]}
        scenes = []
        for name, paths in groups.items():
            scenes.append(process_scene(name, paths, folder, args))
        archive = export_collection(scenes)
        (folder / "bo_suu_tap.zip").write_bytes(archive)

    print("[4/4] Lập chỉ mục từ ảnh đã phục hồi. Hỗ trợ tiếng Anh.")
    index = build_index(scenes)
    results = {}
    for query in args.query or QUERIES:
        matches = search_images(query, index)
        results[query] = [{"scene": scenes[i]["name"], "score": round(score, 5)}
                          for i, score in matches]
        print(query, results[query])
    (folder / "search.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Đã lưu tại", folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy bốn bước hoặc tìm trong bộ sưu tập đã lưu.")
    parser.add_argument("images", type=Path, nargs="*", help="1–3 đường dẫn, ảnh đầu làm mốc")
    parser.add_argument("--collection", type=Path, help="Đọc ZIP đã xuất để tạo lại chỉ mục")
    parser.add_argument("--query", action="append", help="Câu tiếng Anh, có thể lặp lại tùy chọn này")
    parser.add_argument("--noise", type=float, help="Độ lệch chuẩn của nhiễu mô phỏng, 0 để tắt")
    parser.add_argument("--blur", type=float, default=9, help="Độ mờ từ 0 đến 50")
    parser.add_argument("--reference", action="store_true", help="Dùng ảnh đầu khi ghép thất bại")
    parser.add_argument("--output", type=Path, help="Thư mục kết quả")
    args = parser.parse_args()
    if args.collection and args.images:
        parser.error("Chọn đầu vào là ảnh hoặc ZIP.")
    if len(args.images) > 3:
        parser.error("Mỗi lượt nhận tối đa 3 ảnh.")
    if args.query and any(not q.strip() for q in args.query):
        parser.error("Hãy nhập một câu mô tả bằng tiếng Anh.")
    if args.noise is not None and not 0 <= args.noise <= 255:
        parser.error("Chọn mức nhiễu từ 0 đến 255.")
    if not 0 <= args.blur <= 50:
        parser.error("Chọn mức mờ từ 0 đến 50.")
    if args.output is None:
        new_run = datetime.now().strftime("run_%Y%m%d_%H%M%S_%f")
        args.output = ROOT / "outputs" / new_run
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("Chọn thư mục đầu ra mới hoặc trống để giữ lại các kết quả cũ.")
    import cv2
    cv2.setNumThreads(2)
    torch.set_num_threads(min(4, torch.get_num_threads()))
    try:
        run_demo(args)
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"Lỗi: {error}\n")
