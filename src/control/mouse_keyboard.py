import time
import pyautogui

from src.vision.capture import WindowRegion, get_game_window_region

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


def hover_at(rel_x: int, rel_y: int, duration: float = 0.25, region: WindowRegion | None = None) -> tuple[int, int]:
    """Move o mouse suavemente até (rel_x, rel_y) relativo à janela do jogo."""
    win = region or get_game_window_region()
    abs_x, abs_y = win.to_absolute(rel_x, rel_y)
    pyautogui.moveTo(abs_x, abs_y, duration=duration)
    time.sleep(0.25)  # Aguarda tooltip aparecer
    return abs_x, abs_y


def click_at(rel_x: int, rel_y: int, duration: float = 0.2, region: WindowRegion | None = None) -> tuple[int, int]:
    """Move o mouse até (rel_x, rel_y) relativo à janela e clica com o botão esquerdo."""
    win = region or get_game_window_region()
    abs_x, abs_y = win.to_absolute(rel_x, rel_y)
    pyautogui.moveTo(abs_x, abs_y, duration=duration)
    pyautogui.click(abs_x, abs_y)
    return abs_x, abs_y
