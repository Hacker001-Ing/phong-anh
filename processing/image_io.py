"""Đọc ảnh cho cả ứng dụng web và chương trình demo."""

from io import BytesIO

import numpy as np
from PIL import Image, ImageCms, ImageOps


def to_srgb(image):
    """Chuyển từ hệ màu ghi trong tệp sang hệ màu sRGB dùng trên web."""
    icc = image.info.get("icc_profile")
    if icc:
        try:
            source = ImageCms.ImageCmsProfile(BytesIO(icc))
            target = ImageCms.createProfile("sRGB")
            return ImageCms.profileToProfile(image, source, target, outputMode="RGB")
        except (OSError, ValueError, TypeError, ImageCms.PyCMSError):
            # Hồ sơ màu hỏng hoặc không khớp với loại ảnh.
            pass
    return image.convert("RGB")


def read_photo(file, sample=False):
    with Image.open(file) as image:
        if min(image.size) < 32 or image.width * image.height > 50000000:
            raise ValueError("Chọn ảnh có mỗi cạnh từ 32 pixel và tối đa 50 triệu pixel.")
        image = ImageOps.exif_transpose(image)
        # Giữ cách đọc cũ cho bộ mẫu để khớp các số liệu demo đã lưu.
        image = image.convert("RGB") if sample else to_srgb(image)
        image.thumbnail((1152, 1152))
        return np.array(image)
