"""Chạy bằng lệnh python -m streamlit run app.py."""

from html import escape
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
import torch
from PIL import Image

from processing.image_io import read_photo
from processing.stitching import stitch_images
from processing.restoration import restore_image
from processing.search import build_index, search_images, export_collection, read_collection, search_photo
from interface import SAMPLE_NAMES, UI, header, panel_title, landscape, prints

ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="Phòng ảnh", page_icon=str(UI / "aperture.svg"), layout="wide")

cv2.setNumThreads(2)
torch.set_num_threads(min(4, torch.get_num_threads()))
s = st.session_state  # Lưu kết quả riêng cho mỗi phiên trình duyệt.


def sample_collection():
    data = (ROOT / "outputs/demo/bo_suu_tap.zip").read_bytes()
    scenes = read_collection(data)[1:]
    scenes[0]["name"], scenes[1]["name"] = "Ba lô", "Giày thể thao"
    return scenes


def set_collection(scenes):
    if sum(search_photo(scene).size // 3 for scene in scenes) > 32000000:
        raise ValueError("Bộ sưu tập vượt 32 triệu pixel. Tải ZIP và bớt cảnh trước khi thêm.")
    archive = export_collection(scenes) if scenes else None
    if archive and len(archive) > 128 * 1024 * 1024:
        raise ValueError("Bộ sưu tập vượt 128 MB. Hãy tải ZIP hiện tại và bớt cảnh trước khi thêm.")
    s.scenes, s.archive = scenes, archive
    s.index = None
    s.matches = []


def go(step):
    s.step = step




def gallery(images, captions):
    for col, image, title in zip(st.columns(len(images)), images, captions):
        col.image(image, caption=title, width="stretch")


def download(label, image, filename):
    buffer = BytesIO()
    Image.fromarray(image).save(buffer, format="PNG")
    st.download_button(label, buffer.getvalue(), filename, "image/png",
                       width="stretch", on_click="ignore")


def set_inputs(items):
    """Ảnh mẫu và ảnh từ máy dùng chung một danh sách theo thứ tự thêm."""
    s.inputs = items
    s.input_error = ""
    s.aligned = s.source = s.outputs = s.depth = s.effect = None
    s.scores = None
    keys = [item["sample"] for item in items]
    bottle = set(keys) == {"binh_01", "binh_02"} and len(items) == 2
    s.sigma = 20 if bottle else 0
    s.name = "Bình nước" if bottle else (items[0]["name"] if items else "")
    if keys == ["mountain1", "mountain2"]:
        s.name = "Biển mây"


def add_sample(key):
    if len(s.inputs) >= 3 or any(item["sample"] == key for item in s.inputs):
        return
    image = read_photo(ROOT / "assets/images" / (key + ".webp"), sample=True)
    if any(np.array_equal(item["image"], image) for item in s.inputs):
        s.input_error = "Ảnh này đã có trong danh sách."
        return
    item = {"sample": key, "name": SAMPLE_NAMES[key], "image": image}
    set_inputs([*s.inputs, item])


def remove_input(index=None):
    if index is None:
        set_inputs([])
    else:
        set_inputs(s.inputs[:index] + s.inputs[index + 1:])


def upload_photos(target):
    # Đổi key sau mỗi lượt để tệp đã bỏ không tự xuất hiện trở lại.
    key = f"{target}_{s.get(target, 0)}"
    label = "Tải ảnh lên" if target == "picker" else "Thêm ảnh trực tiếp"
    uploads = st.file_uploader(label, type=["png", "jpg", "jpeg", "webp"],
                               accept_multiple_files=True, key=key,
                               label_visibility="collapsed", disabled=target == "picker" and len(s.inputs) >= 3)
    if not uploads:
        return
    s[target] = s.get(target, 0) + 1
    try:
        if target == "picker":
            items = s.inputs.copy()
            for file in uploads:
                image = read_photo(file)
                if any(np.array_equal(item["image"], image) for item in items):
                    continue
                if len(items) == 3:
                    raise ValueError("Tối đa 3 ảnh. Danh sách cũ vẫn được giữ. Hãy bỏ bớt hoặc tải ít ảnh hơn.")
                items.append({"sample": None, "name": Path(file.name).stem, "image": image})
            if len(items) == len(s.inputs):
                raise ValueError("Ảnh này đã có trong danh sách.")
            set_inputs(items)
        else:
            add_direct(uploads)
    except (ValueError, OSError, Image.DecompressionBombError, SyntaxError) as error:
        message = str(error) if isinstance(error, ValueError) else "Tệp ảnh bị lỗi hoặc không đọc được."
        if target == "picker":
            s.input_error = message
        else:
            s.direct_error = message
    st.rerun()


def demo_pair():
    items = [{"name": f"Biển mây {i}", "sample": f"mountain{i}", "image": image}
             for i, image in enumerate(landscape(), 1)]
    set_inputs(items)


def make_reference(index):
    items = s.inputs.copy()
    items.insert(0, items.pop(index))
    set_inputs(items)


def choose_images():
    panel_title("Ảnh đầu vào", "photo", f"{len(s.inputs)} / 3")
    if len(s.inputs) < 3:
        upload_photos("picker")
    else:
        st.caption("Đã đủ 3 ảnh. Bỏ một ảnh để thêm ảnh khác.")
    if s.input_error:
        st.warning(s.input_error)
    selected = [item["sample"] for item in s.inputs]
    with st.container(key="samples"):
        st.html('<div class="sample-label">Ảnh mẫu</div>')
        for i, (key, name) in enumerate(SAMPLE_NAMES.items()):
            if i % 2 == 0:
                columns = st.columns(2, gap="small")
            if key in selected:
                columns[i % 2].button(name, key=f"add_{key}", width="stretch", type="primary",
                                      on_click=remove_input, args=(selected.index(key),))
            else:
                columns[i % 2].button(name, key=f"add_{key}", width="stretch", disabled=len(selected) >= 3,
                                      on_click=add_sample, args=(key,))
    if any(key in SAMPLE_NAMES for key in selected):
        st.caption("Bấm lại ảnh mẫu đã chọn để bỏ ảnh.")
    if len(s.inputs) > 1:
        st.button("Bỏ tất cả ảnh", key="clear", on_click=remove_input, width="stretch")


def empty_preview():
    panel_title("Xem trước", "frame")
    with st.container(key="demo"):
        st.html(prints())
        st.html('<div class="demo-copy"><h3>Thử ghép ảnh phong cảnh</h3>'
                '<p>Dùng hai phần của cùng một ảnh để thử căn chỉnh.</p></div>')
        st.button("Dùng cặp ảnh mẫu", key="example", on_click=demo_pair)


def input_gallery():
    n = len(s.inputs)
    panel_title("Xem trước", "frame", f"{n} ảnh")
    with st.container(key="inputgrid"):
        for index, (column, item) in enumerate(zip(st.columns(n), s.inputs)):
            with column:
                st.image(item["image"], width="stretch")
                st.text(item["name"])
                actions = st.columns(2, vertical_alignment="center")
                if index:
                    actions[0].button("Làm mốc", key=f"ref_{index}", width="stretch",
                                      on_click=make_reference, args=(index,))
                else:
                    actions[0].html('<div class="reference">Ảnh mốc</div>')
                actions[1].button("Bỏ ảnh", key=f"remove_{index}", width="stretch",
                                  on_click=remove_input, args=(index,))
    if n > 1:
        st.caption("Từng ảnh phải có vùng chung với ảnh mốc.")


def show_matches(result):
    for i, pair in enumerate(result["pairs"], 2):
        views = list(pair["views"].values())
        if not views:
            continue
        with st.expander(f"Ảnh 1 và {i}  ·  {pair['inliers']} cặp khớp sau RANSAC"):
            captions = [f"Ban đầu · {pair['raw']}", f"Qua lọc · {pair['filtered']}",
                        f"Inlier · {pair['inliers']}"]
            gallery(views[:3], captions)
            st.caption("Mỗi hình vẽ tối đa 60 đường nối.")
            if len(views) == 5:
                gallery(views[3:], ["Ảnh chồng sau biến đổi", "Pixel hợp lệ của ảnh phụ"])
    if result["status"] == "accepted":
        with st.expander("Khung ghép trước khi cắt viền"):
            gallery([result["canvas"], result["valid_mask"]], ["Khung đầy đủ", "Vùng hợp lệ"])


def align():
    s.aligned = stitch_images([item["image"] for item in s.inputs])
    s.source = s.aligned["image"]
    s.outputs = s.depth = s.effect = s.scores = None


def first_only():
    s.source = s.inputs[0]["image"]
    s.name = s.inputs[0]["name"]


def alignment():
    left, right = st.columns([1, 2.35], gap="medium")
    with left.container(key="controls"):
        choose_images()
    with right.container(key="preview"):
        if not s.inputs:
            empty_preview()
            return
        if s.source is None:
            input_gallery()
            if s.aligned:
                st.warning("rejected · " + s.aligned["reason"])
                st.button("Chỉ dùng ảnh đầu", on_click=first_only, width="stretch")
            label = "Ghép ảnh" if len(s.inputs) > 1 else "Dùng ảnh này"
            if st.button(label, type="primary", width="stretch", key="merge"):
                with st.spinner("Đang căn chỉnh ảnh…"):
                    align()
                st.rerun()
        else:
            h, w = s.source.shape[:2]
            joined = s.aligned["status"] == "accepted"
            panel_title("Ảnh ghép" if joined else "Ảnh đã chọn", "frame", f"{w} × {h} px")
            with st.container(key="result"):
                st.image(s.source, width="stretch")
            if joined:
                st.success("accepted · " + s.aligned["reason"])
            a, b, c = st.columns([1, 1.25, 1.5], vertical_alignment="center")
            a.button("Đổi ảnh", on_click=set_inputs, args=(s.inputs,), width="stretch")
            with b:
                download("Tải ảnh đầu ra", s.source, "anh_dau_ra.png")
            c.button("Tiếp tục phục hồi →", type="primary", on_click=go, args=(1,), width="stretch")
        if s.aligned:
            show_matches(s.aligned)


def restoration():
    if s.source is None:
        st.info("Hãy chọn và xác nhận ảnh ở bước 1.")
        st.button("Về bước căn chỉnh", on_click=go, args=(0,))
        return

    left, right = st.columns([1, 2.35], gap="medium")
    with left.container(key="controls"):
        panel_title("Thông số khử nhiễu", "settings")
        with st.form("filters"):
            sigma = st.slider("Nhiễu Gaussian mô phỏng", 0, 50, s.sigma)
            st.caption("Đặt 0 với ảnh đã có nhiễu. Mức khác 0 dùng ảnh đầu vào làm mốc sạch.")
            strength = st.slider("Mức lọc Non-Local Means", 1, 30, s.strength)
            run = st.form_submit_button("Khử nhiễu", type="primary", width="stretch")
        if run:
            with st.spinner("Đang chạy hai bộ lọc…"):
                s.outputs, s.scores = restore_image(s.source, sigma, strength)
                s.sigma, s.strength = sigma, strength
                s.depth = None
        if s.outputs:
            st.caption(f"Kết quả đang dùng mức nhiễu {s.sigma} và mức lọc {s.strength}.")
            st.button("Tiếp tục xử lý độ sâu →", type="primary", width="stretch", on_click=go, args=(2,))
            download("Tải ảnh phục hồi", s.outputs["restored"], "phuc_hoi.png")

    with right.container(key="preview"):
        if not s.outputs:
            panel_title("Ảnh trước khi xử lý", "frame")
            st.image(s.source, width="stretch")
            return
        panel_title("So sánh hai bộ lọc", "layers")
        keys = ["input", "gaussian", "restored"]
        captions = ["Đầu vào", "Gaussian blur", "Non-Local Means"]
        if s.scores:
            captions = [f"{label} · {s.scores[k]:.2f} dB" for label, k in zip(captions, keys)]
        gallery([s.outputs[k] for k in keys], captions)
        if s.scores:
            st.caption("PSNR càng cao, ảnh càng gần mốc sạch. Bước 3 dùng ảnh Non-Local Means.")
        st.subheader("Cùng một vùng chi tiết")
        height, width = s.source.shape[:2]
        w, h = max(1, width // 4), max(1, height // 6)
        a, b = st.columns(2)
        x = a.slider("Vị trí ngang", 0, width-w, int(width*0.42))
        y = b.slider("Vị trí dọc", 0, height-h, int(height*0.59))
        gallery([s.outputs[k][y:y+h, x:x+w] for k in keys], captions)
        if s.scores:
            with st.expander("Ảnh sạch và sai khác tuyệt đối"):
                gallery([s.outputs["clean"]] + [s.outputs["diff_" + k] for k in keys],
                        ["Mốc sạch", "Đầu vào", "Gaussian", "Non-Local Means"])


def unique_name(base, scenes):
    names = {item["name"] for item in scenes}
    name = base
    count = 2
    while name in names:
        name = f"{base} ({count})"
        count += 1
    return name


def add_direct(uploads):
    """Mỗi tệp là một ảnh tìm kiếm độc lập, không cần khử nhiễu hay ước lượng độ sâu."""
    scenes = s.scenes.copy()
    pixels = sum(search_photo(item).size // 3 for item in scenes)
    for file in uploads:
        image = read_photo(file)
        pixels += image.size // 3
        if pixels > 32000000:
            raise ValueError("Quá 32 triệu pixel. Bộ sưu tập cũ vẫn được giữ. Hãy thử ít ảnh hơn.")
        base = Path(file.name).stem.strip()[:80] or "Ảnh"
        scenes.append({"name": unique_name(base, scenes), "original": image})
    set_collection(scenes)
    s.direct_notice = f"Đã thêm {len(uploads)} ảnh vào bộ sưu tập."


def save_scene():
    name = s.scene_name.strip()
    if not name:
        st.warning("Hãy đặt tên cho cảnh.")
        return
    scene = {"name": unique_name(name, s.scenes), "restored": s.outputs["restored"], "effect": s.effect}
    set_collection([*s.scenes, scene])
    s.step = 3
    st.rerun()


def depth_effect():
    if not s.outputs:
        st.info("Hãy khử nhiễu trước khi ước lượng độ sâu.")
        st.button("Về bước phục hồi", on_click=go, args=(1,))
        return
    restored = s.outputs["restored"]
    left, right = st.columns([1, 2.35], gap="medium")
    with left.container(key="controls"):
        panel_title("Điều chỉnh hậu cảnh", "settings")
        s.blur = st.slider("Độ mờ", 0, 50, s.blur, key="blur_slider")
        s.threshold = st.slider("Ngưỡng giữ nét", 0.0, 1.0, s.threshold, 0.01, key="threshold_slider")
        st.caption("Tăng ngưỡng để thu hẹp vùng gần được giữ nét. Đặt độ mờ về 0 để xem ảnh gốc.")
        # Chỉ nạp thư viện mô hình khi người dùng mở bước này.
        with st.spinner("Đang nạp Depth Anything và tính độ sâu…"):
            from processing.depth import estimate_depth, apply_effect
            if s.depth is None:
                s.depth = estimate_depth(restored)
        result = apply_effect(restored, s.depth, s.blur, s.threshold)
        s.effect = result["effect"]
        st.text_input("Tên cảnh", value=s.name, key="scene_name", max_chars=80)
        if st.button("Lưu và tìm kiếm →", type="primary", width="stretch"):
            save_scene()
        download("Tải ảnh hiệu ứng", s.effect, "hieu_ung.png")
        download("Tải ảnh phục hồi", restored, "phuc_hoi.png")
    with right.container(key="preview"):
        panel_title("So sánh hiệu ứng", "layers")
        gallery([restored, s.effect], ["Ảnh phục hồi", f"Hậu cảnh · mức {s.blur}"])
        gallery([np.uint8(s.depth * 255), result["mask"], result["outline"]],
                ["Độ sâu tương đối", "Vùng giữ nét", "Biên đối tượng"])
        st.caption("Trong bản đồ độ sâu, vùng sáng ở gần máy ảnh hơn. Màu trắng trên vùng chọn giữ nguyên độ nét.")


def collection_controls():
    panel_title("Bộ sưu tập", "library", f"{len(s.scenes)} ảnh")
    st.caption("Ảnh chỉ được giữ trong phiên này. Tải ZIP trước khi đóng hoặc tải lại trang.")
    if s.scenes:
        st.download_button("Tải bộ sưu tập ZIP", s.archive, "bo_suu_tap.zip",
                           "application/zip", width="stretch", on_click="ignore")
    st.html('<div class="sample-label">Thêm ảnh trực tiếp</div>')
    upload_photos("direct_picker")
    st.caption("Ảnh tải ở đây có thể tìm ngay và chỉ có bản gốc.")
    # Giữ vị trí của hai mục mở rộng khi thông báo tạm thời biến mất.
    notice = st.empty()
    if "direct_error" in s:
        notice.warning(s.pop("direct_error"))
    elif "direct_notice" in s:
        notice.success(s.pop("direct_notice"))
    st.button("Về bước 1 để xử lý ảnh", on_click=go, args=(0,), width="stretch")
    version = s.get("zip_version", 0)
    archive_key = f"archive_{version}"
    with st.expander("Nhập bộ sưu tập", expanded=s.get(archive_key) is not None):
        st.caption("Nhập ZIP sẽ thay thế các cảnh hiện có sau khi kiểm tra thành công.")
        file = st.file_uploader("Bộ sưu tập đã xuất", type="zip", key=archive_key)
        if st.button("Nhập ZIP và lập chỉ mục", disabled=file is None) and file is not None:
            with st.spinner("Đang kiểm tra ảnh và lập chỉ mục…"):
                try:
                    scenes = read_collection(file.getvalue())
                except ValueError as error:
                    st.error(str(error))
                    return
                index = build_index(scenes)
                set_collection(scenes)
                s.index = index
                s.zip_version = version + 1
                st.rerun()
    with st.expander("Quản lý ảnh"):
        if st.button("Thêm hai ảnh mẫu"):
            names = [item["name"] for item in s.scenes]
            set_collection(s.scenes + [item for item in sample_collection() if item["name"] not in names])
            st.rerun()
        if s.scenes:
            selected = st.selectbox("Cảnh muốn xóa", range(len(s.scenes)),
                                    format_func=lambda i: s.scenes[i]["name"])
            if st.button("Xóa cảnh đã chọn"):
                set_collection([item for i, item in enumerate(s.scenes) if i != selected])
                st.rerun()


def search():
    left, right = st.columns([1, 2.35], gap="medium")
    with left.container(key="controls"):
        collection_controls()
    with right.container(key="preview"):
        if not s.scenes:
            st.info("Tải ảnh trực tiếp hoặc nhập bộ sưu tập ZIP để tìm kiếm.")
            return
        panel_title("Tìm trong bộ sưu tập", "search")
        with st.form("search"):
            a, b = st.columns([3.6, 1], vertical_alignment="bottom")
            query = a.text_input("Mô tả ảnh bằng tiếng Anh", placeholder="a black water bottle on a table")
            submit = b.form_submit_button("Tìm ảnh", type="primary", width="stretch")
        if submit:
            s.matches = []
            if not query.strip():
                st.warning("Hãy nhập một câu mô tả bằng tiếng Anh.")
            else:
                with st.spinner("Đang so sánh mô tả với các ảnh trong bộ sưu tập…"):
                    if s.index is None:
                        s.index = build_index(s.scenes)
                    s.matches = search_images(query, s.index)
                    s.query = query.strip()
        if s.matches:
            st.html(f'<div class="query">Kết quả cho “{escape(s.query)}”</div>')
            st.caption("Điểm cosine càng cao, ảnh càng phù hợp với mô tả.")
        else:
            st.caption("Tìm kiếm dùng ảnh phục hồi hoặc ảnh tải trực tiếp.")
        show_effect = st.toggle("Hiển thị ảnh hiệu ứng")

        order = s.matches or [(i, None) for i in range(len(s.scenes))]
        with st.container(key="collection"):
            for rank, (i, score) in enumerate(order):
                if rank % 3 == 0:
                    columns = st.columns(3)
                scene = s.scenes[i]
                image = search_photo(scene)
                direct = "original" in scene
                if show_effect and not direct:
                    image = scene["effect"]
                name = escape(scene["name"])
                score_tag = "" if score is None else f'<b>{score:.5f}</b>'
                if score is not None:
                    name = f"{rank+1}. {name}"
                kind = "Tải trực tiếp" if direct else ("Ảnh hiệu ứng" if show_effect else "Ảnh phục hồi")
                with columns[rank % 3]:
                    st.image(image, width="stretch")
                    st.html(f'<div class="photo-label"><span>{name}</span>{score_tag}</div>'
                            f'<div class="photo-kind">{kind}</div>')


try:
    if "step" not in s:
        set_collection(sample_collection())
        set_inputs([])
        s.strength, s.blur, s.threshold = 10, 9, 0.36
        s.step = 0
    header(s.step, go)
    pages = [alignment, restoration, depth_effect, search]
    pages[s.step]()
except Image.UnidentifiedImageError:
    st.error("Không đọc được ảnh. Hãy chọn lại tệp JPG, PNG hoặc WebP hợp lệ.")
except (ValueError, OSError, RuntimeError, cv2.error, Image.DecompressionBombError) as error:
    st.error(f"Không thể xử lý. {error}")
    st.caption("Kiểm tra tệp đầu vào hoặc cấu hình mô hình trong README rồi thử lại.")
