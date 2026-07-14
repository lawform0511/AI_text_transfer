"""PPT 템플릿 색상·에셋 설정 — storage/assets/pptx/theme.json"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pptx.dml.color import RGBColor

BASE_DIR = Path(__file__).resolve().parents[2]
ASSETS_DIR = BASE_DIR / "storage" / "assets" / "pptx"
THEME_PATH = ASSETS_DIR / "theme.json"

DEFAULT_THEME: dict[str, Any] = {
    "colors": {
        "olive": "#5F6F52",
        "olive_dark": "#4A5640",
        "olive_light": "#8A9A7B",
        "olive_muted": "#E8EDE4",
        "gray_900": "#2D2D2D",
        "gray_700": "#4A4A4A",
        "gray_500": "#6B7280",
        "gray_100": "#F3F4F6",
        "gray_50": "#F9FAFB",
        "white": "#FFFFFF",
    },
    "fonts": {"korean": "맑은 고딕"},
    "assets": {"logo": "logo.png", "title_watermark": "title-watermark.png", "toc_sidebar": "toc-sidebar.png"},
    "decorations": {
        "title_corner_circle": True,
        "section_accent_bar": True,
        "footer_bar": True,
    },
    "limits": {"bullets_per_slide": 5, "lines_per_textbox": 6},
}


def load_ppt_theme() -> dict[str, Any]:
    if not THEME_PATH.exists():
        return DEFAULT_THEME.copy()
    try:
        data = json.loads(THEME_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return DEFAULT_THEME.copy()


def rgb(hex_color: str) -> RGBColor:
    normalized = hex_color.lstrip("#")
    return RGBColor(
        int(normalized[0:2], 16),
        int(normalized[2:4], 16),
        int(normalized[4:6], 16),
    )


def color(theme: dict[str, Any], key: str) -> RGBColor:
    colors = theme.get("colors") or {}
    return rgb(str(colors.get(key, DEFAULT_THEME["colors"].get(key, "#000000"))))


def asset_path(theme: dict[str, Any], key: str) -> Path | None:
    assets = theme.get("assets") or {}
    filename = str(assets.get(key, "")).strip()
    if not filename:
        return None
    path = ASSETS_DIR / filename
    return path if path.exists() else None


def korean_font(theme: dict[str, Any]) -> str:
    fonts = theme.get("fonts") or {}
    return str(fonts.get("korean", "맑은 고딕"))
