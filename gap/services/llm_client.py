import json
import os
from typing import Type, TypeVar

from pydantic import BaseModel

from gap.config import settings

T = TypeVar("T", bound=BaseModel)


def _get_openai_client():
    from openai import OpenAI

    return OpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url or None,
    )


def _get_anthropic_client():
    import anthropic

    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))


def llm_extract_structured(
    *,
    system_prompt: str,
    user_content: str,
    response_model: Type[T],
) -> T:
    if settings.llm_provider == "anthropic":
        return _extract_anthropic(system_prompt, user_content, response_model)

    client = _get_openai_client()
    model = settings.openai_model
    is_openai_native = any(p in model.lower() for p in ("gpt-", "o1-", "o3-"))

    if is_openai_native:
        completion = client.beta.chat.completions.parse(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            response_format=response_model,
        )
        return completion.choices[0].message.parsed

    schema_hint = json.dumps(response_model.model_json_schema(), ensure_ascii=False, indent=2)
    full_system = f"{system_prompt}\n\nYou MUST return ONLY a valid JSON object matching this schema:\n{schema_hint}"
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": full_system},
            {"role": "user", "content": user_content},
        ],
        response_format={"type": "json_object"},
    )
    content = completion.choices[0].message.content
    if not content:
        raise ValueError("Empty LLM response")
    return response_model.model_validate(json.loads(content))


def llm_generate_text(
    *,
    system_prompt: str,
    user_content: str,
) -> str:
    if settings.llm_provider == "anthropic":
        client = _get_anthropic_client()
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
        )
        return message.content[0].text

    client = _get_openai_client()
    completion = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    )
    return completion.choices[0].message.content or ""


def _extract_anthropic(system_prompt: str, user_content: str, response_model: Type[T]) -> T:
    client = _get_anthropic_client()
    schema = response_model.model_json_schema()

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_content}],
        tools=[{
            "name": "extract_data",
            "description": "Extract structured data from the text",
            "input_schema": schema,
        }],
        tool_choice={"type": "tool", "name": "extract_data"},
    )

    for block in message.content:
        if block.type == "tool_use":
            return response_model.model_validate(block.input)

    raise ValueError("No tool_use block in Anthropic response")
