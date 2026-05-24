from functools import lru_cache
from langchain_groq import ChatGroq
from app.config.settings import get_settings

settings = get_settings()

@lru_cache()
def get_llm() -> ChatGroq:
    """Return a cached LangChain ChatGroq instance."""
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.llm_model,
        temperature=0.3,
        max_tokens=800,
    )
