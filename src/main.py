# TODO: Adicionar popover/overlay transparente na tela exibindo em tempo real a ação do agente e o que foi detectado na imagem.
from datetime import datetime
import threading

from pynput import keyboard

from src.agent.game_agent import create_game_agent, run_turn
from src.agent.tools import RunContext
from src.config import settings


def main() -> None:
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    ctx = RunContext(run_id=run_id)
    agent = create_game_agent(ctx)

    day_counter = 1
    busy_lock = threading.Lock()
    stop_event = threading.Event()

    print(f"=== Automação Don't Sleep With The Fishes ===")
    print(f"Run ID: {run_id}")
    print(f"[{settings.hotkey_day.upper()}] Executar turno do DIA")
    print(f"[{settings.hotkey_night.upper()}] Executar turno da NOITE")
    print(f"[{settings.hotkey_stop.upper()}] Encerrar automação")

    def trigger_turn(phase: str) -> None:
        nonlocal day_counter
        if not busy_lock.acquire(blocking=False):
            print("[AVISO] O agente já está executando um turno. Aguarde finalizar.")
            return
        try:
            print(f"\n>>> Iniciando {phase.upper()} (Dia {day_counter})...")
            output = run_turn(agent, ctx, phase=phase, day_number=day_counter)
            print(f"<<< Resumo do agente:\n{output}\n")
            if phase == "night":
                day_counter += 1
        except Exception as exc:
            print(f"[ERRO] Falha durante o turno {phase}: {exc}")
        finally:
            busy_lock.release()

    def on_press(key) -> bool | None:
        try:
            key_name = key.name.lower() if hasattr(key, "name") and key.name else str(key).lower()
        except Exception:
            return None

        if key_name == settings.hotkey_day.lower():
            threading.Thread(target=trigger_turn, args=("day",), daemon=True).start()
        elif key_name == settings.hotkey_night.lower():
            threading.Thread(target=trigger_turn, args=("night",), daemon=True).start()
        elif key_name == settings.hotkey_stop.lower():
            print("\nEncerrando automação...")
            stop_event.set()
            return False
        return None

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()


if __name__ == "__main__":
    main()
