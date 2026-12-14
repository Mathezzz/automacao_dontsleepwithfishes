import ctypes
import queue
import threading
import tkinter as tk
from typing import Any


class VisualOverlay:
    """Overlay transparente e click-through no Windows para mostrar detecções e ações do agente."""

    def __init__(self) -> None:
        self._queue: queue.Queue[tuple[list[dict[str, Any]], str, float] | None] = queue.Queue()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def show_detections(self, boxes: list[dict[str, Any]], action_text: str, duration_ms: int = 2000) -> None:
        """Envia detecções (center_x, center_y, label) e texto da ação para desenhar na tela."""
        self._queue.put((boxes, action_text, duration_ms))

    def _run_loop(self) -> None:
        try:
            root = tk.Tk()
        except Exception:
            return

        root.overrideredirect(True)
        root.attributes("-topmost", True)
        transparent_color = "#010101"
        root.config(bg=transparent_color)
        root.attributes("-transparentcolor", transparent_color)

        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        root.geometry(f"{screen_w}x{screen_h}+0+0")

        canvas = tk.Canvas(root, width=screen_w, height=screen_h, bg=transparent_color, highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        # Torna a janela click-through no Windows (WS_EX_LAYERED | WS_EX_TRANSPARENT)
        try:
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x80000 | 0x20)
        except Exception:
            pass

        clear_job: list[str | None] = [None]

        def poll_queue() -> None:
            latest = None
            try:
                while True:
                    item = self._queue.get_nowait()
                    if item is None:
                        root.destroy()
                        return
                    latest = item
            except queue.Empty:
                pass

            if latest is not None:
                boxes, action_text, duration_ms = latest
                canvas.delete("all")

                # Banner no topo esquerdo com a ação atual
                if action_text:
                    canvas.create_rectangle(16, 16, 620, 56, fill="#111827", outline="#38BDF8", width=2)
                    canvas.create_text(
                        28, 36, anchor="w", text=action_text[:80], fill="#F8FAFC", font=("Segoe UI", 11, "bold")
                    )

                # Pontos e rótulos onde elementos foram detectados
                for b in boxes:
                    cx = int(b.get("center_x", 0))
                    cy = int(b.get("center_y", 0))
                    label = str(b.get("name") or b.get("text") or "")[:24]
                    canvas.create_oval(cx - 8, cy - 8, cx + 8, cy + 8, outline="#22C55E", width=3)
                    if label:
                        canvas.create_text(
                            cx + 12, cy, anchor="w", text=label, fill="#22C55E", font=("Segoe UI", 9, "bold")
                        )

                if clear_job[0] is not None:
                    root.after_cancel(clear_job[0])
                    clear_job[0] = None
                if duration_ms > 0:
                    clear_job[0] = root.after(int(duration_ms), lambda: canvas.delete("all"))
                root.update_idletasks()

            root.after(16, poll_queue)

        root.after(16, poll_queue)
        root.mainloop()


_overlay: VisualOverlay | None = None


def get_overlay() -> VisualOverlay:
    global _overlay
    if _overlay is None:
        _overlay = VisualOverlay()
    return _overlay
