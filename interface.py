"""Thành phần hiển thị của Phòng ảnh. Mọi nút và biểu mẫu đều dùng Streamlit."""
from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parent
UI = ROOT / "assets" / "ui"
SAMPLE_NAMES = {
    "binh_01": "Bình nước 1", "binh_02": "Bình nước 2",
    "ba_lo": "Ba lô", "giay": "Giày thể thao",
}
TITLES = [
    ("Căn chỉnh và ghép ảnh", "Chọn một ảnh để xử lý riêng hoặc ghép 2–3 ảnh có vùng chung."),
    ("Khử nhiễu ảnh", "So sánh hai bộ lọc trên cùng một vùng ảnh để kiểm tra độ nét."),
    ("Làm mờ hậu cảnh", "Điều chỉnh vùng giữ nét và so sánh với ảnh phục hồi."),
    ("Tìm ảnh bằng mô tả", "Tìm trong bộ sưu tập bằng tiếng Anh hoặc thêm ảnh trực tiếp từ máy."),
]

# Các biểu tượng nét đơn dùng được cả khi máy không có mạng.
PATHS = {
    "help": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 2.83Q12 12.2 12 14 M12 17v.1",
    "photo": "M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2 M3 17l5-5 3 3 5-6 5 6 M10 8a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0",
    "frame": "M8 3H4q-1 0-1 1v4m13-5h4q1 0 1 1v4m0 8v4q0 1-1 1h-4m-8 0H4q-1 0-1-1v-4M7 7h10v10H7Z",
    "upload": "M12 16V3M6 9l6-6 6 6M3 15v4q0 2 2 2h14q2 0 2-2v-4",
    "download": "M12 3v13m-6-6 6 6 6-6M3 16v3q0 2 2 2h14q2 0 2-2v-3",
    "join": "M9 5H4q-2 0-2 2v10q0 2 2 2h5M15 5h5q2 0 2 2v10q0 2-2 2h-5M12 3v3m0 4v4m0 4v3",
    "settings": "M3 6h4m4 0h10M3 18h10m4 0h4 M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M17 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M3 12h9m4 0h5 M16 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "layers": "M2 7l10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    "search": "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0 M16 16l5 5",
    "library": "M8 4h12q2 0 2 2v9q0 2-2 2H8q-2 0-2-2V6q0-2 2-2 M2 8v11q0 2 2 2h13 M6 14l5-5 4 4 3-3 4 4",
}

def icon(name, color="currentColor"):
    return (f'<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="{color}" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" '
            f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="{PATHS[name]}"/></svg>')


def data_url(raw, mime):
    return f"data:{mime};base64," + b64encode(raw).decode()


@st.cache_data(show_spinner=False)
def styles():
    # Chỉ nhúng phông và ảnh mẫu nhỏ, không đưa dữ liệu người dùng vào CSS.
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    for weight, name in [(400, "Regular"), (500, "Medium"), (600, "SemiBold")]:
        font = data_url((UI / f"{name}.woff2").read_bytes(), "font/woff2")
        css += f"@font-face{{font-family:BeVN;src:url({font});font-weight:{weight};font-display:swap}}"
    for key in SAMPLE_NAMES:
        with Image.open(ROOT / f"assets/images/{key}.webp") as im:
            im.thumbnail((380, 500))
            out = BytesIO()
            im.save(out, "WEBP", quality=85)
        url = data_url(out.getvalue(), "image/webp")
        css += f".st-key-add_{key} button{{--thumb:url({url})}}"
    for name in PATHS:
        svg = data_url(icon(name, "black").encode(), "image/svg+xml")
        css += f":root{{--{name}:url({svg})}}"
    return f"<style>{css}</style>"


def landscape():
    """Hai phần chồng lấp của một ảnh phong cảnh để thử phép ghép."""
    with Image.open(UI / "mountain.jpg") as im:
        photo = np.array(im.convert("RGB"))
    return [photo[85:935, :1080].copy(), photo[85:935, 720:].copy()]


@st.cache_data(show_spinner=False)
def prints():
    tags = []
    for i, photo in enumerate(landscape(), 1):
        im = Image.fromarray(photo)
        im.thumbnail((760, 600))
        buffer = BytesIO()
        im.save(buffer, "JPEG", quality=88)
        url = data_url(buffer.getvalue(), "image/jpeg")
        tags.append(f'<img src="{url}" alt="Phong cảnh núi, phần {i}">')
    return '<div class="prints">' + "".join(tags) + '</div>'


def panel_title(title, symbol, note=""):
    glyph = data_url(icon(symbol, "#343843").encode(), "image/svg+xml")
    st.html(f'<div class="panel-title"><img alt="" src="{glyph}"><h2>{escape(title)}</h2>'
            f'<span>{escape(note)}</span></div>')


@st.dialog("Hướng dẫn sử dụng")
def guide():
    st.markdown("""**1. Căn chỉnh**  
Chọn một ảnh hoặc 2–3 ảnh cùng cảnh. Có thể kết hợp ảnh mẫu với ảnh từ máy. Ảnh đầu là mốc. Nếu ghép thất bại, hãy đổi ảnh mốc hoặc dùng riêng ảnh đầu.

**2. Phục hồi**  
Để nhiễu mô phỏng ở 0 cho ảnh đã có nhiễu. Tăng mức này khi muốn kiểm thử và đo PSNR. Sau khi chỉnh, bấm Khử nhiễu để cập nhật kết quả.

**3. Độ sâu**  
Vùng trắng trên mặt nạ được giữ nét. Tăng ngưỡng để thu hẹp vùng này. Đặt tên rồi lưu để tìm kiếm.

**4. Tìm kiếm**  
Có thể tải ảnh trực tiếp ở đây. Thử mô tả bằng tiếng Anh, ví dụ *a pair of blue sneakers*. Tải ZIP trước khi đóng hoặc làm mới trang để lưu bộ sưu tập.""")


def header(step, navigate):
    st.html(styles())
    with st.container(key="topbar"):
        logo, nav, help_col = st.columns([1, 2.7, 1], vertical_alignment="center")
        with logo:
            mark = data_url((UI / "aperture.svg").read_bytes(), "image/svg+xml")
            st.html(f'<div class="brand"><img alt="" src="{mark}">Phòng ảnh</div>')
        with nav.container(key="nav"):
            for i, (column, name) in enumerate(zip(st.columns(4), ["Căn chỉnh", "Phục hồi", "Độ sâu", "Tìm kiếm"])):
                column.button(name, key=f"step{i}", type="primary" if step == i else "secondary",
                              on_click=navigate, args=(i,), width="stretch")
        if help_col.button("Hướng dẫn", key="help"):
            guide()
    title, text = TITLES[step]
    st.html(f'<div class="page-title"><h1>{title}</h1><p>{text}</p></div>')
