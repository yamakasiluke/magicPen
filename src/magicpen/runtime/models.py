from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from magicpen.config import Settings


def create_chat_model(settings: Settings) -> BaseChatModel | None:
    if settings.model.provider == "mock":
        return None

    kwargs: dict[str, Any] = {"temperature": settings.model.temperature}
    if settings.model.provider in {"auto", ""}:
        return init_chat_model(settings.model.model, **kwargs)
    return init_chat_model(
        settings.model.model,
        model_provider=settings.model.provider,
        **kwargs,
    )
