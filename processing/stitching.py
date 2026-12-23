"""Ghép 1–3 ảnh RGB. Ảnh đầu tiên làm mốc tọa độ."""

import cv2
import numpy as np


def corners(image):
    height, width = image.shape[:2]
    return np.float32([[0, 0], [width, 0], [width, height], [0, height]])


def retry_matches(matcher, desc, ref_desc, good, src, dst, image_size):
    """Thử lại cho hai ảnh chụp lệch khung có nhiều cặp khớp nhầm."""
    # Giữ cặp A -> B khi tìm ngược B -> A cũng ra đúng điểm ban đầu.
    reverse = matcher.knnMatch(ref_desc, desc, k=2)
    mutual = []
    for i, match in enumerate(good):
        first, second = reverse[match.trainIdx]
        if first.trainIdx == match.queryIdx and first.distance < 0.75 * second.distance:
            mutual.append(i)
    if len(mutual) < 20:
        return None

    # Khi lia máy, đa số điểm chung dịch gần cùng hướng và khoảng cách.
    delta = dst[mutual] - src[mutual]
    deviation = np.linalg.norm(delta - np.median(delta, axis=0), axis=1)
    indices = np.array(mutual)[deviation <= 0.06 * image_size]
    if len(indices) < 20:
        return None

    # Cho phép sai số 5 pixel, nhưng đòi ít nhất 20 điểm và 50% đồng ý.
    matrix, mask = cv2.findHomography(src[indices], dst[indices], cv2.RANSAC, 5.0)
    if matrix is None or mask is None or not np.isfinite(matrix).all():
        return None
    if mask.sum() < max(20, 0.5 * len(indices)):
        return None
    return indices, matrix, mask


def match_pair(reference, other):
    """Tìm phép biến đổi từ ảnh other sang ảnh reference."""
    sift = cv2.SIFT_create()
    points, desc = sift.detectAndCompute(cv2.cvtColor(other, cv2.COLOR_RGB2GRAY), None)
    ref_points, ref_desc = sift.detectAndCompute(cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY), None)
    info = {"raw": 0, "filtered": 0, "inliers": 0, "views": {}}
    if desc is None or ref_desc is None or len(ref_desc) < 2:
        return None, info, "Ảnh có quá ít chi tiết để tìm điểm chung."

    matcher = cv2.BFMatcher(cv2.NORM_L2)
    pairs = matcher.knnMatch(desc, ref_desc, k=2)
    raw = [pair[0] for pair in pairs if pair]
    good = []
    for pair in pairs:
        if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance:
            good.append(pair[0])

    def draw(matches):
        # Chỉ giới hạn số đường hiển thị. Phép tính dùng tất cả các cặp.
        return cv2.drawMatches(other, points, reference, ref_points, matches[:60], None,
                               matchColor=(0, 220, 120),
                               flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS)

    info["raw"] = len(raw)
    info["filtered"] = len(good)
    info["views"]["01_truoc_loc"] = draw(raw)
    info["views"]["02_sau_loc"] = draw(good)
    if len(good) < 8:
        return None, info, "Còn dưới 8 cặp điểm sau khi lọc."

    src = np.float32([points[m.queryIdx].pt for m in good])
    dst = np.float32([ref_points[m.trainIdx].pt for m in good])
    matrix, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
    if len(good) >= 20 and (mask is None or mask.sum() < 0.5 * len(good)):
        size = max(reference.shape[:2] + other.shape[:2])
        retry = retry_matches(matcher, desc, ref_desc, good, src, dst, size)
        if retry is not None:
            indices, matrix, mask = retry
            good = [good[i] for i in indices]
            dst = dst[indices]
            info["retry"] = True
            info["filtered"] = len(good)
            info["views"]["02_sau_loc"] = draw(good)

    if matrix is None or mask is None or not np.isfinite(matrix).all():
        return None, info, "Không tính được phép căn chỉnh."

    keep = mask.ravel().astype(bool)
    inliers = [m for m, ok in zip(good, keep) if ok]
    info["inliers"] = len(inliers)
    info["views"]["03_inliers"] = draw(inliers)
    if len(inliers) < 8 or len(inliers) < 0.5 * len(good):
        return None, info, "Cần ít nhất 8 inlier và 50% số cặp qua lọc."

    # Các cặp trùng hoặc dồn vào một điểm có thể tạo ra phép ghép sai.
    area = cv2.contourArea(cv2.convexHull(dst[keep]))
    if area < 0.005 * reference.shape[0] * reference.shape[1]:
        return None, info, "Các điểm khớp nằm quá sát nhau."

    quad = cv2.perspectiveTransform(corners(other)[None], matrix)[0]
    limit = 4 * max(reference.shape + other.shape)
    if not cv2.isContourConvex(quad) or not np.all(np.abs(quad) < limit):
        return None, info, "Khung ảnh sau biến đổi bị méo quá mức."
    ratio = cv2.contourArea(quad) / (other.shape[0] * other.shape[1])
    if not 0.15 <= ratio <= 6:
        return None, info, "Diện tích sau biến đổi bất thường."
    return matrix, info, "Đủ cặp khớp và khung biến đổi hợp lệ."


def crop_valid(image, valid, x, y, width, height):
    """Thử cắt bớt mép trên/dưới hoặc trái/phải để lấy thêm vùng ảnh mới."""
    best = image[y:y + height, x:x + width]
    for margin in [0, 1, height // 50, height // 20, height // 10]:
        top, bottom = y + margin, y + height - margin
        columns = valid[top:bottom].all(axis=0)
        left, right = x, x + width
        while left > 0 and columns[left - 1]:
            left -= 1
        while right < len(columns) and columns[right]:
            right += 1
        candidate = image[top:bottom, left:right]
        if candidate.size > best.size:
            best = candidate
    return best


def stitch_images(images):
    """Trả trạng thái, lý do, kết quả và ảnh minh họa để giao diện sử dụng."""
    if not 1 <= len(images) <= 3:
        raise ValueError("Chọn từ 1 đến 3 ảnh.")
    ref = images[0]
    result = {"status": "rejected", "reason": "", "image": None, "pairs": []}
    if len(images) == 1:
        result.update(status="single", reason="Dùng ảnh đơn.", image=ref.copy())
        return result

    transforms = [np.eye(3)]
    for index, image in enumerate(images[1:], start=2):
        matrix, info, reason = match_pair(ref, image)
        # Nhiều cặp khớp nhưng chưa đạt ngưỡng. Thử giảm nhiễu khi dò điểm.
        # Ảnh dùng để ghép vẫn giữ nguyên độ nét.
        if matrix is None and info["inliers"] >= 20 and 2 * info["inliers"] < info["filtered"]:
            soft_ref = cv2.GaussianBlur(ref, (0, 0), 1.2)
            soft_image = cv2.GaussianBlur(image, (0, 0), 1.2)
            candidate, details, message = match_pair(soft_ref, soft_image)
            if candidate is not None and details["inliers"] >= 20:
                matrix, info, reason = candidate, details, message
                info["smoothed"] = True
        result["pairs"].append(info)
        if matrix is None:
            result["reason"] = f"Ảnh {index}. {reason} Chọn lại ảnh hoặc dùng ảnh đầu."
            return result
        transforms.append(matrix)

    # Dời khung để các tọa độ âm cũng nằm trong ảnh đầu ra.
    boxes = [cv2.perspectiveTransform(corners(im)[None], m)[0]
             for im, m in zip(images, transforms)]
    points = np.vstack(boxes)
    xmin, ymin = np.floor(points.min(axis=0)).astype(int)
    xmax, ymax = np.ceil(points.max(axis=0)).astype(int)
    size = (int(xmax - xmin), int(ymax - ymin))
    if size[0] * size[1] > 6 * sum(im.shape[0] * im.shape[1] for im in images):
        result["reason"] = "Khung ghép quá lớn. Chọn lại ảnh tham chiếu."
        return result

    shift = np.float64([[1, 0, -xmin], [0, 1, -ymin], [0, 0, 1]])
    merged = cv2.warpPerspective(ref, shift, size)
    valid = cv2.warpPerspective(np.ones(ref.shape[:2], np.uint8), shift, size).astype(bool)
    ref_mask = valid.copy()
    for image, matrix, info in zip(images[1:], transforms[1:], result["pairs"]):
        warped = cv2.warpPerspective(image, shift @ matrix, size)
        # Dùng mask riêng để giữ cả những pixel đen thật trên thân bình.
        white = np.full(image.shape[:2], 255, np.uint8)
        covered = cv2.warpPerspective(white, shift @ matrix, size) == 255
        overlap = ref_mask & covered
        if overlap.sum() < 0.05 * min(ref_mask.sum(), covered.sum()):
            result["reason"] = "Vùng chồng lấp quá nhỏ. Chọn ảnh có nhiều phần chung hơn."
            return result

        overlay = merged.copy()
        overlay[covered] = warped[covered]
        overlay[overlap] = cv2.addWeighted(merged, 0.5, warped, 0.5, 0)[overlap]
        info["views"]["04_anh_chong"] = overlay
        info["views"]["05_vung_warp"] = covered.astype(np.uint8) * 255
        # Mặc định giữ ảnh mốc. Nếu phải lọc lại, tìm đường nối ít lệch màu và biên.
        new_pixels = covered & ~valid
        if info.get("retry"):
            masks = [mask.astype(np.uint8) * 255 for mask in (valid, covered)]
            finder = cv2.detail_DpSeamFinder("COLOR_GRAD")
            try:
                seams = finder.find([merged, warped], [(0, 0), (0, 0)], masks)
                new_pixels |= covered & (seams[1].get() > 0)
            except cv2.error:
                pass  # Không tìm được đường nối thì giữ ảnh mốc ở vùng chung.
        merged[new_pixels] = warped[new_pixels]
        valid |= covered

    h, w = ref.shape[:2]
    result["valid_mask"] = valid.astype(np.uint8) * 255
    result["canvas"] = merged
    horizontal = crop_valid(merged, valid, -xmin, -ymin, w, h)
    # Đổi hàng và cột để xét cả trường hợp ghép theo chiều dọc.
    vertical = crop_valid(merged.swapaxes(0, 1), valid.T, -ymin, -xmin, h, w)
    best = max(horizontal, vertical.swapaxes(0, 1), key=lambda im: im.size)
    result["image"] = best.copy()
    result.update(status="accepted", reason="Đủ điểm khớp và vùng chồng hợp lệ.")
    if any(pair.get("retry") for pair in result["pairs"]):
        result["reason"] = "Ghép thành công sau khi lọc điểm theo hai chiều."
    if any(pair.get("smoothed") for pair in result["pairs"]):
        result["reason"] = "Đã giảm nhiễu khi dò điểm và ghép bằng ảnh đầu vào."
    return result
