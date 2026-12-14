from pathlib import Path
from typing import Any

import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR

from src.config import settings

_ocr_engine: RapidOCR | None = None


def _get_ocr() -> RapidOCR:
    global _ocr_engine
    if _ocr_engine is None:
        _ocr_engine = RapidOCR()
    return _ocr_engine


def extract_text_with_boxes(image_rgb: np.ndarray) -> list[dict[str, Any]]:
    """Executa RapidOCR na imagem e retorna textos com centro (x, y) e confiança."""
    ocr = _get_ocr()
    result, _ = ocr(image_rgb)
    if not result:
        return []

    items: list[dict[str, Any]] = []
    for box, text, score in result:
        xs = [pt[0] for pt in box]
        ys = [pt[1] for pt in box]
        center_x = int(sum(xs) / len(xs))
        center_y = int(sum(ys) / len(ys))
        items.append(
            {
                "text": text,
                "confidence": round(float(score), 3),
                "center_x": center_x,
                "center_y": center_y,
            }
        )
    return items


def detect_templates(
    image_rgb: np.ndarray,
    threshold: float = 0.8,
    only_names: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Procura arquivos .png em assets/templates/ usando Template Matching (OpenCV)."""
    templates_dir = settings.templates_dir
    if not templates_dir.exists():
        return []

    gray_screen = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    detections: list[dict[str, Any]] = []

    for tpl_path in sorted(templates_dir.glob("*.png")):
        if only_names is not None and tpl_path.stem not in only_names:
            continue
        tpl = cv2.imread(str(tpl_path), cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            continue
        h, w = tpl.shape[:2]
        if h > gray_screen.shape[0] or w > gray_screen.shape[1]:
            continue

        res = cv2.matchTemplate(gray_screen, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val >= threshold:
            center_x = int(max_loc[0] + w / 2)
            center_y = int(max_loc[1] + h / 2)
            detections.append(
                {
                    "name": tpl_path.stem,
                    "confidence": round(float(max_val), 3),
                    "center_x": center_x,
                    "center_y": center_y,
                }
            )

    return detections
