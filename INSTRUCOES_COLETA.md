# Instruções de Coleta Inicial e Calibração

Antes de gravar a run final para o YouTube, siga estes passos rápidos para calibrar a visão do agente:

## 1. Título exato da janela do jogo
- Abra o jogo em **modo janela** (Windowed).
- Verifique o título exato na barra superior da janela (ex: `Don't Sleep With The Fishes`).
- Se for diferente, atualize `GAME_WINDOW_TITLE` no seu arquivo `.env`.

## 2. Recortes de Templates (OpenCV) — Opcional, mas muito recomendado
Para que o agente encontre botões e ícones instantaneamente **sem gastar tokens de VLM**, tire pequenos prints (usando `Win + Shift + S` no Windows) e salve como `.png` dentro de `assets/templates/`:
- `heart.png` — ícone do coração no canto superior esquerdo
- `btn_fish.png` — botão de pescar
- `btn_eat.png` — botão de comer
- `btn_sleep.png` — botão de dormir / encerrar dia
- `btn_continue.png` — botão de continuar/voltar a dormir à noite

> **Dica:** Os nomes dos arquivos (sem `.png`) são exatamente o que o agente enxerga em `templates_found`.

## 3. Primeira Run de Teste (Geração de Dataset)
- Rode `python -m src.main` e pressione `F8` (Dia) e `F9` (Noite) algumas vezes.
- Todas as capturas serão salvas automaticamente em `screenshots/run_YYYYMMDD_HHMMSS/`.
- Se quiser treinar um modelo **YOLO** no futuro, essas imagens já estarão prontas para rotulagem (ex: no Roboflow ou Label Studio).
