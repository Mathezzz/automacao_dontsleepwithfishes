import threading
import time

import mss
import numpy as np
from PIL import Image
from pynput import keyboard

from src.config import settings
from src.ui.overlay import get_overlay
from src.vision.capture import get_game_window_region
from src.vision.ocr_detector import detect_templates, extract_text_with_boxes


def main() -> None:
    stop_event = threading.Event()
    overlay = get_overlay()

    def on_press(key) -> bool | None:
        try:
            key_name = key.name.lower() if hasattr(key, "name") and key.name else str(key).lower()
        except Exception:
            return None
        if key_name == settings.hotkey_stop.lower():
            print("\nEncerrando visão computacional...")
            stop_event.set()
            return False
        return None

    listener = keyboard.Listener(on_press=on_press)
    listener.start()

    print("=== Modo Visão Computacional (Somente Leitura + Overlay) ===")
    print(f"Pressione [{settings.hotkey_stop.upper()}] ou Ctrl+C para encerrar.")

    with mss.mss() as sct:
        try:
            while not stop_event.is_set():
                win = get_game_window_region()
                monitor_box = {
                    "left": win.left,
                    "top": win.top,
                    "width": win.width,
                    "height": win.height,
                }
                raw = sct.grab(monitor_box)
                img_rgb = np.array(Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX"))

                templates = detect_templates(img_rgb)
                ocr_items = extract_text_with_boxes(img_rgb)

                # Converte coordenadas relativas à janela para absolutas de tela no overlay
                boxes = []
                for t in templates:
                    ax, ay = win.to_absolute(t["center_x"], t["center_y"])
                    boxes.append({"center_x": ax, "center_y": ay, "name": f"{t['name']} ({t['confidence']})"})
                for o in ocr_items:
                    ax, ay = win.to_absolute(o["center_x"], o["center_y"])
                    boxes.append({"center_x": ax, "center_y": ay, "text": o["text"]})

                status = f"Visão: {len(templates)} templates | {len(ocr_items)} textos OCR"
                overlay.show_detections(boxes, status, duration_ms=1200)
                tpl_names = ", ".join(t["name"] for t in templates) or "nenhum"
                print(f"[{status}] TPL: {tpl_names}")

                time.sleep(0.8)
        except KeyboardInterrupt:
            print("\nEncerrando visão computacional...")
            stop_event.set()


if __name__ == "__main__":
    main()
