"""Bảo đảm mọi câu người dùng nói đều được tra tài liệu trước khi LLM trả lời.

Chỉ dặn trong system prompt là chưa đủ: hội thoại càng dài LLM càng hay bỏ qua tool, rồi tự trả
lời hoặc nói nhầm là không có thông tin (số đo trong docs/EVALUATION.md). Vì vậy code tự chạy
``search_knowledge`` với câu vừa nghe và ghi vào ngữ cảnh như một lượt gọi tool bình thường.
Cách này cũng bớt một lượt gọi LLM nên trả lời nhanh hơn. LLM vẫn gọi tool thêm được.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from loguru import logger
from pipecat.frames.frames import Frame, LLMContextFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

from .config import AgentConfig
from .knowledge import KnowledgeBase
from .tools import SEARCH_KNOWLEDGE, search_knowledge


def pending_question(messages: list[Any]) -> str | None:
    """Câu người dùng vừa nói mà chưa được tra. None nếu lượt này không phải do người dùng nói."""
    last = messages[-1] if messages else None
    if not isinstance(last, dict) or last.get("role") != "user":
        return None
    content = last.get("content")
    return content.strip() or None if isinstance(content, str) else None


def search_messages(kb: KnowledgeBase, cfg: AgentConfig, question: str) -> list[dict[str, Any]]:
    """Cặp message (gọi tool, kết quả tool) theo định dạng chung của LLMContext."""
    result = search_knowledge(kb, cfg, question)
    logger.info(
        "tool={} auto query={!r} found={} top_score={}",
        SEARCH_KNOWLEDGE,
        question,
        result["found"],
        result["results"][0]["score"] if result["results"] else None,
    )
    call_id = f"auto_{uuid.uuid4().hex[:12]}"
    arguments = json.dumps({"query": question}, ensure_ascii=False)
    function = {"name": SEARCH_KNOWLEDGE, "arguments": arguments}
    return [
        {
            "role": "assistant",
            "tool_calls": [{"id": call_id, "type": "function", "function": function}],
        },
        {
            "role": "tool",
            "tool_call_id": call_id,
            "content": json.dumps(result, ensure_ascii=False),
        },
    ]


class KnowledgePrefetcher(FrameProcessor):
    """Đặt ngay trước LLM trong pipeline."""

    def __init__(self, kb: KnowledgeBase, cfg: AgentConfig, **kwargs):
        super().__init__(**kwargs)
        self._kb = kb
        self._cfg = cfg

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame) and direction == FrameDirection.DOWNSTREAM:
            question = pending_question(frame.context.messages)
            if question:
                frame.context.add_messages(search_messages(self._kb, self._cfg, question))
        await self.push_frame(frame, direction)
