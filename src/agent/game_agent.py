from uuid import uuid4

from langchain.agents import create_agent
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

from src.agent.prompts import SYSTEM_PROMPT
from src.agent.tools import RunContext, build_tools
from src.config import settings


class TokenUsageLogger(BaseCallbackHandler):
    """Registra o consumo de tokens imediatamente após cada chamada à LLM."""

    def __init__(self, ctx: RunContext) -> None:
        self.ctx = ctx

    def on_llm_end(self, response, **kwargs) -> None:
        input_tokens = 0
        output_tokens = 0
        total_tokens = 0

        for gen_list in getattr(response, "generations", []):
            for gen in gen_list:
                msg = getattr(gen, "message", None)
                usage = getattr(msg, "usage_metadata", None) if msg else None
                if isinstance(usage, dict):
                    input_tokens += int(usage.get("input_tokens", 0) or 0)
                    output_tokens += int(usage.get("output_tokens", 0) or 0)
                    total_tokens += int(usage.get("total_tokens", 0) or 0)

        if total_tokens > 0:
            self.ctx.log_decision(
                "llm_token_usage",
                {
                    "model": settings.openrouter_model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                },
            )


def create_game_agent(ctx: RunContext):
    """Cria o agente LangChain com memória de curto prazo (InMemorySaver) e tools do jogo."""
    llm = ChatOpenAI(
        model=settings.openrouter_model,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        temperature=0.2,
        max_retries=3,
    )
    tools = build_tools(ctx)
    checkpointer = InMemorySaver()

    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
    return agent


def run_turn(agent, ctx: RunContext, phase: str, day_number: int) -> str:
    """Executa um turno (day ou night) com trace dedicado no Langfuse (quando configurado)."""
    ctx.phase = phase
    ctx.day_number = day_number
    ctx.trace_id = f"{ctx.run_id}_{phase}_{day_number:02d}_{uuid4().hex[:6]}"

    callbacks = [TokenUsageLogger(ctx)]
    if settings.langfuse_enabled and settings.langfuse_public_key and settings.langfuse_secret_key:
        from langfuse.langchain import CallbackHandler

        callbacks.append(CallbackHandler())

    trace_name = f"{phase}_{day_number:02d}"

    prompt_text = (
        f"Início do turno: {phase.upper()} (Dia {day_number}). "
        "Verifique suas anotações, escaneie a tela, cheque sua saúde/energia se necessário e execute a melhor ação para este turno."
    )

    config = {
        "configurable": {"thread_id": ctx.run_id},
        "callbacks": callbacks,
        "run_name": trace_name,
        "metadata": {
            "langfuse_session_id": ctx.run_id,
            "phase": phase,
            "day": day_number,
        },
    }

    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt_text}]},
        config=config,
    )
    messages = result.get("messages", [])

    # Poda retornos antigos de scan_screen/hover_and_read para evitar crescimento exponencial de tokens
    if len(messages) > 6:
        for msg in messages[:-6]:
            if isinstance(msg, ToolMessage) and getattr(msg, "name", "") in {"scan_screen", "hover_and_read"}:
                msg.content = "[scan anterior omitido]"
        try:
            agent.update_state(config, {"messages": messages})
        except Exception:
            pass

    input_tokens = 0
    output_tokens = 0
    total_tokens = 0
    for msg in messages:
        usage = getattr(msg, "usage_metadata", None)
        if isinstance(usage, dict):
            input_tokens += int(usage.get("input_tokens", 0) or 0)
            output_tokens += int(usage.get("output_tokens", 0) or 0)
            total_tokens += int(usage.get("total_tokens", 0) or 0)

    ctx.log_decision(
        "token_usage",
        {
            "model": settings.openrouter_model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
        },
    )

    return str(messages[-1].content) if messages else ""
