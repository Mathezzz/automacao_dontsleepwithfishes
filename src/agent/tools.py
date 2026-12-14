import json
import time
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from langchain_core.tools import tool

from src.config import settings
from src.control.mouse_keyboard import click_at, hover_at
from src.ui.overlay import get_overlay
from src.vision.capture import capture_game_screen
from src.vision.ocr_detector import detect_templates, extract_text_with_boxes
from src.vision.vlm_fallback import analyze_screenshot_with_vlm


class RunContext:
    """Estado compartilhado da run atual (logs, contador de passos e bloco de anotações)."""

    def __init__(self, run_id: str) -> None:
        self.run_id = run_id
        self.phase = "day"
        self.day_number = 1
        self.step = 0
        self.trace_id = f"{run_id}_init"
        self.last_vision_id: Optional[str] = None
        self.notes: list[str] = []

    def next_step(self) -> int:
        self.step += 1
        return self.step

    def new_vision_id(self) -> str:
        vid = f"vis_{self.step:03d}_{uuid4().hex[:6]}"
        self.last_vision_id = vid
        return vid

    def log_vision(
        self,
        vision_id: str,
        screenshot_path: str,
        ocr_texts: list[dict],
        templates_found: list[dict],
    ) -> None:
        log_file = settings.logs_dir / f"{self.run_id}_vision.jsonl"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "vision_id": vision_id,
            "day": self.day_number,
            "phase": self.phase,
            "step": self.step,
            "screenshot_path": screenshot_path,
            "templates_found": templates_found,
            "ocr_texts": ocr_texts,
        }
        with log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def log_decision(self, action: str, details: dict) -> None:
        log_file = settings.logs_dir / f"{self.run_id}_decisions.jsonl"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "vision_id": self.last_vision_id,
            "day": self.day_number,
            "phase": self.phase,
            "step": self.step,
            "action": action,
            "details": details,
        }
        with log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"[{self.phase.upper()} D{self.day_number:02d} | step {self.step}] {action}: {details}")


def build_tools(ctx: RunContext) -> list:
    """Cria as tools do agente vinculadas ao contexto da run atual."""

    @tool
    def scan_screen(use_vlm: bool = False, vlm_question: Optional[str] = None) -> str:
        """Captura a tela do jogo, salva a imagem e retorna textos (OCR) e elementos detectados.
        Use use_vlm=True apenas quando o OCR/detector não for suficiente para entender a tela."""
        step = ctx.next_step()
        path, img_rgb, region = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}", step)
        ocr_items = extract_text_with_boxes(img_rgb)
        templates = detect_templates(img_rgb)
        vision_id = ctx.new_vision_id()
        ctx.log_vision(vision_id, str(path), ocr_items, templates)
        if settings.overlay_enabled:
            get_overlay().show_detections(templates, f"scan_screen ({len(templates)} templates, {len(ocr_items)} OCR)")

        # Fechamento automático do jornal se estiver aberto
        close_tpl = next((t for t in templates if t["name"] == "close_daily_journal_notes"), None)
        close_ocr = next((o for o in ocr_items if "close journal" in o["text"].lower()), None)
        journal_auto_closed = False
        if close_tpl or close_ocr:
            target = close_tpl or close_ocr
            cx, cy = target["center_x"], target["center_y"]
            c_abs_x, c_abs_y = click_at(cx, cy)
            ctx.log_decision("auto_close_journal", {"rel_x": cx, "rel_y": cy, "abs_x": c_abs_x, "abs_y": c_abs_y})
            journal_auto_closed = True

        tpl_str = ", ".join(f"{t['name']}({t['center_x']},{t['center_y']})" for t in templates) or "nenhum"
        ocr_str = ", ".join(f"{o['text']}({o['center_x']},{o['center_y']})" for o in ocr_items) or "nenhum"
        parts = [
            f"vision_id={vision_id} | win={region.width}x{region.height}",
            f"TPL: {tpl_str}",
            f"OCR: {ocr_str}",
        ]
        if journal_auto_closed:
            parts.append("journal_auto_closed=True")
        if use_vlm:
            question = vlm_question or "Descreva o estado atual da tela, botões disponíveis, itens visíveis e qualquer texto de evento."
            parts.append(f"VLM: {analyze_screenshot_with_vlm(path, question)}")

        ctx.log_decision("scan_screen", {"use_vlm": use_vlm, "screenshot": str(path)})
        return "\n".join(parts)

    @tool
    def hover_and_read(x: int, y: int) -> str:
        """Move o mouse até (x, y) relativo à janela do jogo, aguarda o tooltip e lê o texto via OCR."""
        step = ctx.next_step()
        abs_x, abs_y = hover_at(x, y)
        path, img_rgb, _ = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}_hover", step)
        ocr_items = extract_text_with_boxes(img_rgb)
        vision_id = ctx.new_vision_id()
        ctx.log_vision(vision_id, str(path), ocr_items, [])
        ctx.log_decision("hover_and_read", {"rel_x": x, "rel_y": y, "abs_x": abs_x, "abs_y": abs_y})
        ocr_str = ", ".join(f"{o['text']}({o['center_x']},{o['center_y']})" for o in ocr_items) or "nenhum"
        return f"vision_id={vision_id} | hover=({x},{y}) | OCR: {ocr_str}"

    @tool
    def click_item(x: int, y: int, reason: str) -> str:
        """Clica na posição (x, y) relativa à janela do jogo e registra o motivo no log."""
        abs_x, abs_y = click_at(x, y)
        ctx.log_decision("click_item", {"rel_x": x, "rel_y": y, "abs_x": abs_x, "abs_y": abs_y, "reason": reason})
        return f"Clicado em ({x}, {y}) [abs: ({abs_x}, {abs_y})]. Motivo registrado: {reason}"

    @tool
    def write_notes(note: str, replace: bool = False) -> str:
        """Anota informações importantes no bloco de anotações da run (itens no barco, eventos, saúde).
        Se replace=True, substitui todas as anotações anteriores."""
        if replace:
            ctx.notes = [note]
        else:
            ctx.notes.append(note)
        ctx.log_decision("write_notes", {"note": note, "replace": replace})
        return f"Anotação salva. Total de notas: {len(ctx.notes)}."

    @tool
    def read_notes() -> str:
        """Lê todas as anotações salvas no bloco de anotações da run atual."""
        if not ctx.notes:
            return "Bloco de anotações vazio."
        return "\n".join(f"- {n}" for n in ctx.notes)

    @tool
    def fish_action(rod_x: int, rod_y: int, timeout_seconds: float = 15.0) -> str:
        """Clica na vara de pesca em (rod_x, rod_y), monitora a tela até detectar 'click_to_catch_fish' ou 'peixe_fisgado',
        clica para fisgar, aguarda 0.5s e lê com OCR o que foi pescado."""
        abs_x, abs_y = click_at(rod_x, rod_y)
        ctx.log_decision("fish_cast", {"rel_x": rod_x, "rel_y": rod_y, "abs_x": abs_x, "abs_y": abs_y})

        target_names = {"click_to_catch_fish", "peixe_fisgado"}
        deadline = time.monotonic() + timeout_seconds
        poll_count = 0

        while time.monotonic() < deadline:
            poll_count += 1
            step = ctx.next_step()
            path, img_rgb, _ = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}_fish", step)
            templates = detect_templates(img_rgb, only_names=target_names)
            bite = next((t for t in templates if t["name"] in target_names), None)
            if bite:
                catch_x, catch_y = bite["center_x"], bite["center_y"]
                c_abs_x, c_abs_y = click_at(catch_x, catch_y)
                time.sleep(0.5)

                res_step = ctx.next_step()
                res_path, res_img, _ = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}_catch", res_step)
                ocr_items = extract_text_with_boxes(res_img)
                vision_id = ctx.new_vision_id()
                ctx.log_vision(vision_id, str(res_path), ocr_items, templates)
                ctx.log_decision(
                    "fish_catch",
                    {
                        "template": bite["name"],
                        "rel_x": catch_x,
                        "rel_y": catch_y,
                        "abs_x": c_abs_x,
                        "abs_y": c_abs_y,
                    },
                )
                return json.dumps(
                    {
                        "status": "caught",
                        "template": bite["name"],
                        "clicked_at": {"rel_x": catch_x, "rel_y": catch_y},
                        "vision_id": vision_id,
                        "ocr_after_catch": ocr_items,
                    },
                    ensure_ascii=False,
                )
            time.sleep(0.25)

        ctx.log_decision("fish_timeout", {"polls": poll_count, "timeout_seconds": timeout_seconds})
        return json.dumps({"status": "timeout", "message": "Nenhum peixe fisgou dentro do tempo limite."}, ensure_ascii=False)

    @tool
    def check_journal_note(x: int, y: int) -> str:
        """Abre a nova nota do jornal em (x, y), lê o conteúdo com OCR e fecha o jornal automaticamente."""
        abs_x, abs_y = click_at(x, y)
        ctx.log_decision("open_journal", {"rel_x": x, "rel_y": y, "abs_x": abs_x, "abs_y": abs_y})
        time.sleep(0.4)

        step = ctx.next_step()
        path, img_rgb, _ = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}_journal", step)
        ocr_items = extract_text_with_boxes(img_rgb)
        templates = detect_templates(img_rgb, only_names={"close_daily_journal_notes"})
        vision_id = ctx.new_vision_id()
        ctx.log_vision(vision_id, str(path), ocr_items, templates)

        close_tpl = templates[0] if templates else None
        close_ocr = next((o for o in ocr_items if "close journal" in o["text"].lower()), None)
        closed = False
        if close_tpl or close_ocr:
            target = close_tpl or close_ocr
            cx, cy = target["center_x"], target["center_y"]
            c_abs_x, c_abs_y = click_at(cx, cy)
            ctx.log_decision("close_journal", {"rel_x": cx, "rel_y": cy, "abs_x": c_abs_x, "abs_y": c_abs_y})
            closed = True

        journal_text = " ".join(o["text"] for o in ocr_items)
        return json.dumps(
            {
                "vision_id": vision_id,
                "journal_text": journal_text,
                "closed": closed,
            },
            ensure_ascii=False,
        )

    @tool
    def batch_hover_and_read(targets: list[dict[str, Any]]) -> str:
        """Recebe uma lista de alvos [{"label": "heart", "x": 103, "y": 90}, ...],
        faz hover em cada um, lê o tooltip próximo ao cursor via OCR e retorna um resumo único."""
        lines: list[str] = []
        radius_sq = 350 * 350

        for target in targets:
            label = str(target.get("label", "item"))
            x = int(target["x"])
            y = int(target["y"])

            step = ctx.next_step()
            abs_x, abs_y = hover_at(x, y)
            path, img_rgb, _ = capture_game_screen(ctx.run_id, f"{ctx.phase}_d{ctx.day_number:02d}_bhover", step)
            ocr_items = extract_text_with_boxes(img_rgb)

            nearby = [
                o for o in ocr_items
                if (o["center_x"] - x) ** 2 + (o["center_y"] - y) ** 2 <= radius_sq
            ]
            selected = nearby if nearby else ocr_items

            vision_id = ctx.new_vision_id()
            ctx.log_vision(vision_id, str(path), selected, [])
            ctx.log_decision("batch_hover_and_read", {"label": label, "rel_x": x, "rel_y": y, "abs_x": abs_x, "abs_y": abs_y})
            if settings.overlay_enabled:
                get_overlay().show_detections([{"center_x": x, "center_y": y, "name": label}], f"hover: {label}")

            text_summary = " | ".join(o["text"] for o in selected) if selected else "sem texto"
            lines.append(f"{label}({x},{y}): {text_summary}")

        return "\n".join(lines)

    return [
        scan_screen,
        hover_and_read,
        batch_hover_and_read,
        click_item,
        fish_action,
        check_journal_note,
        write_notes,
        read_notes,
    ]
