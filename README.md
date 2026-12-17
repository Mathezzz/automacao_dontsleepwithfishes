# 🎣 Automação: *Don't Sleep With The Fishes* (IA + Visão Computacional)

> A ideia desse projeto surgiu enquanto eu assistia a live do streamer **CAP Joga** jogando *Don't Sleep With The Fishes* — pensei: *"será que dá para colocar uma IA jogando isso em tempo real por cima da janela do jogo?"* 😄

O resultado é um agente autônomo em Python que enxerga a tela do jogo, passa o mouse para ler tooltips, toma decisões de sobrevivência com **LangChain** (`google/gemini-2.5-flash-lite` via OpenRouter) e ainda exibe um **overlay transparente *click-through*** em tempo real mostrando o que está detectando.

---

## 🏆 O que o agente já conseguiu fazer
- **Chegou até o Dia 6** em uma das runs de teste (`run_20261213_211445`), gerenciando energia, fome e eventos noturnos.
- **Leitura automática do jornal do dia:** detecta a nova nota (`new_page_on_journal_to_read`), abre, lê o texto com OCR e fecha automaticamente.
- **Status por *hover*:** passa o mouse no coração (saúde), na barriga (fome) e na barra de energia para ler os tooltips antes de decidir.
- **Pesca e reparos:** usa a vara de pesca (`fish_action` monitorando a fisgada), repara o barco com a caixa de ferramentas e decide quando comer para racionar comida.
- **Modo Visão Computacional standalone:** `python -m src.run_visao_computacional` para jogar manualmente enquanto vê o overlay de detecções em ~60 FPS.

---

## ⚙️ Instalação

```powershell
cd automacao_dontsleepwithfishes
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e preencha sua `OPENROUTER_API_KEY` (e opcionalmente as chaves do **Langfuse** com `LANGFUSE_ENABLED=true`).

## 🎮 Como Usar

1. Abra o jogo **Don't Sleep With The Fishes**.
2. Execute o agente:
   ```powershell
   python -m src.main
   ```
3. Use as hotkeys:
   - **`F8`**: Executa o turno do **Dia**
   - **`F9`**: Executa o turno da **Noite**
   - **`F10`**: Encerra a automação

Para rodar apenas o overlay de visão computacional (sem o agente mexer no mouse):
```powershell
python -m src.run_visao_computacional
```
