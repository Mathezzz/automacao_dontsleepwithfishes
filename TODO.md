# TODO & Anotações de Desenvolvimento

Este arquivo centraliza pendências, ideias de evolução e decisões técnicas do projeto **Automação Don't Sleep With The Fishes**.

## Pendentes / Próximas Features
- [ ] **Varredura planejada por múltiplos hovers:** Permitir que o agente planeje uma sequência de *hovers* por várias partes da tela, colete múltiplas leituras de tooltips/OCR e envie ao final um resumo consolidado do estado para o Gemini antes de decidir a ação.
- [ ] **Calibração de pesca (`click_to_catch_fish` / `peixe_fisgado`):** Validar em tempo real com `python -m src.run_visao_computacional` se o template da exclamação/peixe fisgado está sendo detectado com confiança >= `0.8`.
- [ ] **Estados da barra de fome e energia:** Adicionar recortes de todos os níveis em `assets/templates/` (ex: `hungry_level_1..3`, `energy_consumed`, `one_energy_to_act`, `two_energy_to_act`).
- [ ] **Treino de modelo YOLO:** Usar as screenshots acumuladas em `screenshots/` para treinar um detector YOLO customizado, substituindo ou complementando o Template Matching do OpenCV.
- [ ] **Habilitar Langfuse em produção:** Configurar `LANGFUSE_ENABLED=true` e as chaves no `.env` para gravar os traces completos da partida para o vídeo do YouTube.

## Decisões Técnicas Registradas
- **Visão híbrida:** OpenCV Template Matching + RapidOCR como camada principal (custo zero) e VLM (`google/gemini-2.5-flash-lite` via OpenRouter) apenas como fallback.
- **Controle por hotkeys:** `F8` (Dia), `F9` (Noite) e `F10` (Parar) para evitar capturas durante animações de transição.
- **Otimização de tokens:** Saída compacta (`TPL: ... | OCR: ...`) e poda automática de `scan_screen`/`hover_and_read` antigos no histórico do `InMemorySaver`.
