from pathlib import Path

from src.agent.tools import RunContext, build_tools
from src.config import settings
from src.vision.capture import WindowRegion


def test_window_region_to_absolute():
    region = WindowRegion(left=100, top=200, width=800, height=600, title="Test")
    assert region.to_absolute(50, 30) == (150, 230)


def test_notes_tools_and_decision_log(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "logs_dir", tmp_path)
    ctx = RunContext(run_id="test_run")
    tools = {t.name: t for t in build_tools(ctx)}

    assert tools["read_notes"].invoke({}) == "Bloco de anotações vazio."

    res = tools["write_notes"].invoke({"note": "Tenho 1 lanterna e 2 peixes"})
    assert "Total de notas: 1" in res

    notes = tools["read_notes"].invoke({})
    assert "Tenho 1 lanterna e 2 peixes" in notes

    log_file = tmp_path / "test_run_decisions.jsonl"
    assert log_file.exists()
    assert "write_notes" in log_file.read_text(encoding="utf-8")


def test_vision_log_and_fish_action(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "logs_dir", tmp_path)
    monkeypatch.setattr(settings, "screenshots_dir", tmp_path)

    ctx = RunContext(run_id="fish_run")
    ctx.trace_id = "trace_test_01"

    # Mock captura, OCR, templates e clique
    monkeypatch.setattr("src.agent.tools.click_at", lambda x, y: (x, y))
    monkeypatch.setattr("src.agent.tools.time.sleep", lambda _: None)
    monkeypatch.setattr(
        "src.agent.tools.capture_game_screen",
        lambda run_id, phase, step: (tmp_path / f"s{step}.png", None, WindowRegion(0, 0, 800, 600, "Game")),
    )
    monkeypatch.setattr(
        "src.agent.tools.detect_templates",
        lambda img, **kwargs: [{"name": "peixe_fisgado", "confidence": 0.95, "center_x": 400, "center_y": 300}],
    )
    monkeypatch.setattr(
        "src.agent.tools.extract_text_with_boxes",
        lambda img: [{"text": "Caught a Salmon!", "confidence": 0.99, "center_x": 400, "center_y": 250}],
    )

    tools = {t.name: t for t in build_tools(ctx)}
    res = tools["fish_action"].invoke({"rod_x": 100, "rod_y": 200, "timeout_seconds": 2.0})
    assert "caught" in res
    assert "Caught a Salmon!" in res

    vision_log = tmp_path / "fish_run_vision.jsonl"
    decisions_log = tmp_path / "fish_run_decisions.jsonl"
    assert vision_log.exists()
    assert decisions_log.exists()
    assert "trace_test_01" in vision_log.read_text(encoding="utf-8")
    assert "fish_catch" in decisions_log.read_text(encoding="utf-8")


def test_batch_hover_and_read_filters_nearby_text(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "logs_dir", tmp_path)
    monkeypatch.setattr(settings, "screenshots_dir", tmp_path)
    monkeypatch.setattr(settings, "overlay_enabled", False)

    ctx = RunContext(run_id="batch_run")
    monkeypatch.setattr("src.agent.tools.hover_at", lambda x, y: (x, y))
    monkeypatch.setattr(
        "src.agent.tools.capture_game_screen",
        lambda run_id, phase, step: (tmp_path / f"b{step}.png", None, WindowRegion(0, 0, 1920, 1080, "Game")),
    )
    monkeypatch.setattr(
        "src.agent.tools.extract_text_with_boxes",
        lambda img: [
            {"text": "Health: Good", "confidence": 0.99, "center_x": 120, "center_y": 100},
            {"text": "END DAY", "confidence": 0.99, "center_x": 1760, "center_y": 980},
        ],
    )

    tools = {t.name: t for t in build_tools(ctx)}
    res = tools["batch_hover_and_read"].invoke(
        {"targets": [{"label": "heart", "x": 103, "y": 90}]}
    )
    assert "heart(103,90): Health: Good" in res
    assert "END DAY" not in res
