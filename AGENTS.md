# AGENTS.md — Automação *Don't Sleep With The Fishes*

## Proposta do Projeto
Agente autônomo em Python que joga **Don't Sleep With The Fishes** em tempo real ("por cima" da janela do jogo), controlado por hotkeys (`F8` Dia, `F9` Noite, `F10` Parar), com foco em gravação de conteúdo para o YouTube e observabilidade completa no **Langfuse**.

## Arquitetura e Módulos (`src/`)
- `src/config.py`: Configurações via `pydantic-settings` (`.env`), hotkeys e criação automática das pastas `screenshots/`, `logs/` e `assets/templates/`.
- `src/vision/capture.py`: Localiza a janela do jogo (`pygetwindow`), captura a tela (`mss`) e salva cada frame em `screenshots/<run_id>/`.
- `src/vision/ocr_detector.py`: Camada rápida de visão usando `RapidOCR` + Template Matching (`OpenCV`) com os `.png` de `assets/templates/`.
- `src/vision/vlm_fallback.py`: Chamada multimodal (`google/gemini-2.5-flash-lite` via OpenRouter) usada apenas quando OCR/templates não bastam.
- `src/control/mouse_keyboard.py`: Emulação de mouse (`hover_at`, `click_at`) convertendo coordenadas relativas à janela para absolutas de tela.
- `src/agent/tools.py`: Tools do agente (`scan_screen`, `hover_and_read`, `click_item`, `write_notes`, `read_notes`) e registro de decisões em `logs/<run_id>_decisions.jsonl`.
- `src/agent/prompts.py`: System prompt com as regras do jogo e diretrizes de raciocínio.
- `src/agent/game_agent.py`: Criação do agente com `create_agent`, memória de curto prazo (`InMemorySaver`) e `CallbackHandler` do Langfuse (1 trace por turno agrupado por `session_id`).
- `src/main.py`: Listener global de hotkeys (`pynput`) que dispara os turnos de Dia e Noite.

## Como Realizar Alterações
1. Mantenha a separação de responsabilidades entre **visão** (`src/vision`), **controle** (`src/control`) e **agente** (`src/agent`).
2. Novas ações no jogo devem ser expostas como tools em `src/agent/tools.py` e documentadas em `src/agent/prompts.py`.
3. Sempre adicione ou atualize testes unitários em `tests/` ao modificar lógica de coordenadas, estado/notas ou logs.

## Padrão de Versionamento (Git)
- **Commits por feature/contexto:** Cada commit deve agrupar apenas alterações de um mesmo contexto ou feature, com mensagem clara e descritiva.
- **Branches e Merge:** Desenvolva novas features em branches dedicadas (ex: `feat/nome-da-feature`) e integre na branch principal usando **merge sem fast-forward** (`git merge --no-ff <branch>`).

## TODO / Próximas Features
- [ ] **Varredura planejada por múltiplos hovers:** Permitir que o agente planeje uma sequência de *hovers* por várias partes da tela, colete múltiplas leituras de tooltips/OCR e envie ao final um resumo consolidado do estado para o Gemini antes de decidir a ação.
- [ ] **Popover/Overlay em tempo real:** Exibir um popover/overlay por cima da janela mostrando a ação atual do agente e o que foi detectado na imagem.
