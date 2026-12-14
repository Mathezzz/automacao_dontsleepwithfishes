# Automação: Don't Sleep With The Fishes (IA + LangChain + Langfuse)

Agente autônomo em Python que joga **Don't Sleep With The Fishes** em tempo real por cima da janela do jogo, controlado por hotkeys de teclado para separar turnos de Dia e Noite.

## Instalação

```bash
cd automacao_dontsleepwithfishes
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

Copie `.env.example` para `.env` e preencha suas chaves (`OPENROUTER_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`).

## Uso

1. Abra o jogo **Don't Sleep With The Fishes** em modo janela.
2. Execute:
   ```bash
   python -m src.main
   ```
3. Use as hotkeys:
   - `F8`: Executa o turno do **Dia**
   - `F9`: Executa o turno da **Noite**
   - `F10`: Encerra a automação
