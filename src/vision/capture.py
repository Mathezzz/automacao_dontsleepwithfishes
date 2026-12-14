from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import mss
import numpy as np
import pygetwindow as gw
from PIL import Image

from src.config import settings


@dataclass
class WindowRegion:
    left: int
    top: int
    width: int
    height: int
    title: str

    def to_absolute(self, rel_x: int, rel_y: int) -> tuple[int, int]:
        """Converte coordenadas relativas à janela para coordenadas absolutas da tela."""
        return self.left + rel_x, self.top + rel_y


def get_game_window_region(title_query: Optional[str] = None) -> WindowRegion:
    """Localiza a janela do jogo pelo título. Faz fallback para o monitor principal se não encontrar."""
    query = title_query or settings.game_window_title
    windows = [w for w in gw.getWindowsWithTitle(query) if w.width > 0 and w.height > 0]
    if windows:
        win = windows[0]
        return WindowRegion(
            left=win.left,
            top=win.top,
            width=win.width,
            height=win.height,
            title=win.title,
        )

    with mss.mss() as sct:
        monitor = sct.monitors[1]
        return WindowRegion(
            left=monitor["left"],
            top=monitor["top"],
            width=monitor["width"],
            height=monitor["height"],
            title="FULLSCREEN_FALLBACK",
        )


def capture_game_screen(
    run_id: str,
    phase: str,
    step: int,
    region: Optional[WindowRegion] = None,
) -> tuple[Path, np.ndarray, WindowRegion]:
    """Captura a tela do jogo, salva em screenshots/<run_id>/ e retorna (caminho, imagem_rgb, região)."""
    win_region = region or get_game_window_region()
    run_dir = settings.screenshots_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%H%M%S_%f")[:-3]
    filename = f"{phase}_step{step:03d}_{timestamp}.png"
    output_path = run_dir / filename

    monitor_box = {
        "left": win_region.left,
        "top": win_region.top,
        "width": win_region.width,
        "height": win_region.height,
    }

    with mss.mss() as sct:
        raw = sct.grab(monitor_box)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        img.save(output_path)
        img_np = np.array(img)

    return output_path, img_np, win_region
