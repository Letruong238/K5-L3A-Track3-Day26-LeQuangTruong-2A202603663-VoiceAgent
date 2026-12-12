from __future__ import annotations

import json

import pytest
from pipecat.adapters.llm.services.anthropic_adapter import AnthropicLLMAdapter
from pipecat.frames.frames import LLMContextFrame
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.tests.utils import run_test

from voice_agent.config import load_config
from voice_agent.grounding import KnowledgePrefetcher, pending_question
from voice_agent.knowledge import KnowledgeBase, parse_markdown

KB = KnowledgeBase(parse_markdown("## Giờ mở cửa thư viện?\nTừ 8 giờ đến 21 giờ.\n"))


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        ([], None),
        ([{"role": "user", "content": " giờ mở cửa "}], "giờ mở cửa"),
        ([{"role": "user", "content": "  "}], None),
        ([{"role": "assistant", "content": "Xin chào"}], None),
        # Lời nhắc nội bộ của Pipecat và kết quả tool không phải câu người dùng nói.
        ([{"role": "developer", "content": "ask them to repeat"}], None),
        ([{"role": "tool", "tool_call_id": "x", "content": "{}"}], None),
    ],
)
def test_pending_question(messages, expected):
    assert pending_question(messages) == expected


async def run_through(context: LLMContext, env: dict[str, str]) -> list:
    processor = KnowledgePrefetcher(KB, load_config(env))
    await run_test(
        processor,
        frames_to_send=[LLMContextFrame(context=context)],
        expected_down_frames=[LLMContextFrame],
    )
    return context.messages


async def test_user_question_is_always_searched(base_env):
    context = LLMContext([{"role": "user", "content": "thư viện mở cửa mấy giờ"}])
    messages = await run_through(context, base_env)
    assert [m["role"] for m in messages] == ["user", "assistant", "tool"]
    result = json.loads(messages[-1]["content"])
    assert result["found"] is True and "21 giờ" in result["results"][0]["answer"]
    assert messages[1]["tool_calls"][0]["id"] == messages[2]["tool_call_id"]


async def test_out_of_scope_gives_found_false(base_env):
    context = LLMContext([{"role": "user", "content": "giá vàng hôm nay"}])
    messages = await run_through(context, base_env)
    assert json.loads(messages[-1]["content"])["found"] is False


async def test_greeting_turn_is_untouched(base_env):
    context = LLMContext([{"role": "developer", "content": "Hãy chào"}])
    assert len(await run_through(context, base_env)) == 1


async def test_anthropic_accepts_message_shape(base_env):
    """Message tự tạo phải đổi được sang tool_use/tool_result của Anthropic."""
    context = LLMContext([{"role": "user", "content": "thư viện mở cửa mấy giờ"}])
    await run_through(context, base_env)
    params = await AnthropicLLMAdapter().get_llm_invocation_params(
        context, enable_prompt_caching=False
    )
    kinds = [b["type"] for m in params["messages"] for b in m["content"] if isinstance(b, dict)]
    assert kinds[-2:] == ["tool_use", "tool_result"]
