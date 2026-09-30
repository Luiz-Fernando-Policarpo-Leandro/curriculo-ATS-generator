import os
import logging
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

try:
    from langchain_core.exceptions import (
        ModelRateLimitError,
        ModelConnectionError,
        ModelTimeoutError,
        ModelAPIError,
    )
except ImportError:
    try:
        from langchain_core.exceptions import LangChainException

        class ModelRateLimitError(LangChainException):
            pass

        class ModelConnectionError(LangChainException):
            pass

        class ModelTimeoutError(LangChainException):
            pass

        class ModelAPIError(LangChainException):
            pass
    except ImportError:
        class ModelRateLimitError(Exception):
            pass

        class ModelConnectionError(Exception):
            pass

        class ModelTimeoutError(Exception):
            pass

        class ModelAPIError(Exception):
            pass

load_dotenv()

logger = logging.getLogger(__name__)

PROVIDERS = {
    "gemini": {
        "cls": ChatOpenAI,
        "env": "GEMINI_API_KEY",
        "models": [
            {
                "name": "gemini-3.8-flash",
                "kwargs": lambda key: {
                    "model": "gemini-3.8-flash",
                    "openai_api_base": "https://generativelanguage.googleapis.com/v1beta/openai/",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "gemini-3.7-flash",
                "kwargs": lambda key: {
                    "model": "gemini-3.7-flash",
                    "openai_api_base": "https://generativelanguage.googleapis.com/v1beta/openai/",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "gemini-3.5-flash",
                "kwargs": lambda key: {
                    "model": "gemini-3.5-flash",
                    "openai_api_base": "https://generativelanguage.googleapis.com/v1beta/openai/",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
        ],
    },
    "groq": {
        "cls": ChatOpenAI,
        "env": "GROQ_API_KEY",
        "models": [
            {
                "name": "qwen/qwen3.8-27b",
                "kwargs": lambda key: {
                    "model": "qwen/qwen3.8-27b",
                    "openai_api_base": "https://api.groq.com/openai/v1",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "openai/gpt-oss-120b",
                "kwargs": lambda key: {
                    "model": "openai/gpt-oss-120b",
                    "openai_api_base": "https://api.groq.com/openai/v1",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "qwen/qwen3.6-27b",
                "kwargs": lambda key: {
                    "model": "qwen/qwen3.6-27b",
                    "openai_api_base": "https://api.groq.com/openai/v1",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "openai/gpt-oss-20b",
                "kwargs": lambda key: {
                    "model": "openai/gpt-oss-20b",
                    "openai_api_base": "https://api.groq.com/openai/v1",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
        ],
    },
    "openai": {
        "cls": ChatOpenAI,
        "env": "OPENAI_API_KEY",
        "models": [
            {
                "name": "gpt-4o-mini",
                "kwargs": lambda key: {
                    "model": "gpt-4o-mini",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "gpt-4.1-mini",
                "kwargs": lambda key: {
                    "model": "gpt-4.1-mini",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
        ],
    },
    "anthropic": {
        "cls": ChatAnthropic,
        "env": "ANTHROPIC_API_KEY",
        "models": [
            {
                "name": "claude-3-5-haiku-20241022",
                "kwargs": lambda key: {
                    "model": "claude-3-5-haiku-20241022",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
            {
                "name": "claude-3-5-sonnet-20241022",
                "kwargs": lambda key: {
                    "model": "claude-3-5-sonnet-20241022",
                    "api_key": key,
                    "temperature": 0.7,
                },
            },
        ],
    },
}

RETRYABLE_ERRORS = (
    ModelRateLimitError,
    ModelConnectionError,
    ModelTimeoutError,
    ModelAPIError,
)


def get_llm() -> ChatOpenAI | ChatAnthropic:
    for provider_name, provider in PROVIDERS.items():
        key = os.getenv(provider["env"])
        if key:
            model_config = provider["models"][0]
            return provider["cls"](**model_config["kwargs"](key))

    keys = ", ".join(p["env"] for p in PROVIDERS.values())
    raise EnvironmentError(
        f"Nenhuma chave API encontrada. Configure ao menos uma de: {keys} no .env"
    )


def _model_candidates(provider: dict) -> list[dict]:
    models = provider.get("models")
    if models:
        return models
    return [{"name": provider.get("model", "default"), "kwargs": provider["kwargs"]}]


def _quota_exhausted(error: Exception) -> bool:
    message = str(error).lower()
    return "insufficient_quota" in message or "no credits remaining" in message


def try_provider(provider_name: str, provider: dict, prompt_chain) -> str:
    """Try a single provider with the given chain. Returns response content or raises."""
    key = os.getenv(provider["env"])
    if not key:
        raise ValueError(f"Chave API não configurada para {provider_name}")

    for model_config in _model_candidates(provider):
        llm = provider["cls"](**model_config["kwargs"](key))
        chain = prompt_chain | llm
        response = chain.invoke({
            "curriculo": "",
            "vaga": "",
            "provedor": provider_name,
            "modelo_usado": model_config["name"],
        })
        return response.content
    raise RuntimeError(f"Nenhum modelo disponível para o provedor '{provider_name}'")


def call_with_fallback(
    variables: dict,
    prompt_factory,
    provider_order: list[str] | None = None,
) -> str:
    """Invoke a prompt chain with automatic provider failover on retryable errors.

    Args:
        variables: Dict of variables to pass to prompt.invoke().
        prompt_factory: A function that returns a ChatPromptTemplate.
        provider_order: Optional list of provider names to try in order.
            Defaults to the order in PROVIDERS dict.

    Returns:
        The response content from the first successful provider.

    Raises:
        RuntimeError: A user-friendly message if all providers fail.
    """
    order = provider_order or list(PROVIDERS.keys())
    failures: list[tuple[str, str]] = []

    for provider_name in order:
        if provider_name not in PROVIDERS:
            logger.warning(f"Provider '{provider_name}' not found in PROVIDERS config")
            continue

        provider = PROVIDERS[provider_name]
        key = os.getenv(provider["env"])
        if not key:
            logger.info(f"Skipping {provider_name}: API key not configured")
            continue

        for model_config in _model_candidates(provider):
            model_name = model_config["name"]
            try:
                llm = provider["cls"](**model_config["kwargs"](key))
                prompt = prompt_factory(provider_name=provider_name, model_name=model_name)
                chain = prompt | llm
                payload = {
                    **variables,
                    "provedor": provider_name,
                    "modelo_usado": model_name,
                }
                response = chain.invoke(payload)
                return response.content

            except RETRYABLE_ERRORS as e:
                failures.append((f"{provider_name}/{model_name}", f"{type(e).__name__}: {e}"))
                logger.warning(
                    f"Provider '{provider_name}' model '{model_name}' failed with retryable error, "
                    f"trying next model/provider: {type(e).__name__}: {e}"
                )
                if _quota_exhausted(e):
                    logger.warning(
                        f"Provider '{provider_name}' has no remaining quota; skipping its other models"
                    )
                    break
                continue
            except Exception as e:
                failures.append((f"{provider_name}/{model_name}", f"{type(e).__name__}: {e}"))
                logger.warning(
                    f"Provider '{provider_name}' model '{model_name}' failed: {type(e).__name__}: {e}"
                )
                if _quota_exhausted(e):
                    logger.warning(
                        f"Provider '{provider_name}' has no remaining quota; skipping its other models"
                    )
                    break
                continue

    if failures:
        details = "; ".join(f"{name}: {message}" for name, message in failures)
        raise RuntimeError(
            "Nenhum provedor de IA disponível no momento. "
            f"Detalhes: {details}. "
            "Verifique as chaves da API, o saldo/créditos e tente outro modelo/provedor."
        )

    raise RuntimeError("Nenhum provedor conseguiu processar a solicitação")
