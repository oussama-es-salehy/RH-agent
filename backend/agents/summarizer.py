from services.openrouter_client import OpenRouterClient


async def generate_summary(
    cv_data: dict,
    score: dict,
    client: OpenRouterClient | None = None,
) -> str:
    llm = client or OpenRouterClient()
    from agents.qwen_processor import SYSTEM_PROMPTS

    text = await llm.chat(
        model=__import__("config").settings.qwen_model,
        endpoint=__import__("config").settings.qwen_api_endpoint,
        system=SYSTEM_PROMPTS["summarize"],
        user_content=f"CV:\n{cv_data}\n\nScore:\n{score}",
        max_tokens=500,
    )
    return text.strip()
