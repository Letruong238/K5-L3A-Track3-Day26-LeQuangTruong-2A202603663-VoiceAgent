"""Hỏi LLM thật (bằng chữ, không qua giọng nói) cả bộ eval trong MỘT cuộc trò chuyện liền mạch.

Mục đích: xem câu trả lời có bám tài liệu khi hội thoại dài không. Mặc định chạy như bot: code tra
tài liệu trước (grounding.py). Thêm --no-prefetch để tắt, khi đó LLM tự quyết có gọi tool không.
Chỉ hỗ trợ LLM_PROVIDER=anthropic. Tốn tiền API.

    python scripts/grounding_check.py claude-haiku-4-5 claude-sonnet-4-6
"""

from __future__ import annotations

import json
import sys

import anthropic

from voice_agent.cli import EVAL_PATH
from voice_agent.config import load_config
from voice_agent.evaluation import load_cases
from voice_agent.grounding import search_messages
from voice_agent.knowledge import KnowledgeBase
from voice_agent.prompts import build_system_prompt
from voice_agent.tools import knowledge_tool_schema, search_knowledge


def main(models: list[str], prefetch: bool) -> None:
    cfg = load_config()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    schema = knowledge_tool_schema()
    parameters = {
        "type": "object",
        "properties": schema.properties,
        "required": schema.required,
    }
    tools = [{"name": schema.name, "description": schema.description, "input_schema": parameters}]
    client = anthropic.Anthropic(api_key=cfg.api_key("anthropic"))
    cases = load_cases(EVAL_PATH)
    for model in models or [cfg.model_for("llm")]:
        messages: list[dict] = []
        searched = 0
        print(f"\n### {model}")
        for case in cases:
            messages.append({"role": "user", "content": case.question})
            used = False
            if prefetch:
                call, result = search_messages(kb, cfg, case.question)
                call_id, arguments = call["tool_calls"][0]["id"], call["tool_calls"][0]["function"]
                block = {
                    "type": "tool_use",
                    "id": call_id,
                    "name": schema.name,
                    "input": json.loads(arguments["arguments"]),
                }
                messages.append({"role": "assistant", "content": [block]})
                content = result["content"]
                block = {"type": "tool_result", "tool_use_id": call_id, "content": content}
                messages.append({"role": "user", "content": [block]})
            while True:
                reply = client.messages.create(
                    model=model,
                    max_tokens=cfg.llm_max_tokens,
                    system=build_system_prompt(cfg),
                    tools=tools,
                    messages=messages,
                    extra_body={"temperature": cfg.llm_temperature},
                )
                content = [b.model_dump(exclude_none=True) for b in reply.content]
                messages.append({"role": "assistant", "content": content})
                calls = [b for b in reply.content if b.type == "tool_use"]
                if not calls:
                    break
                used = True
                results = [
                    {
                        "type": "tool_result",
                        "tool_use_id": call.id,
                        "content": json.dumps(
                            search_knowledge(kb, cfg, call.input.get("query", "")),
                            ensure_ascii=False,
                        ),
                    }
                    for call in calls
                ]
                messages.append({"role": "user", "content": results})
            searched += used
            text = " ".join(b.text for b in reply.content if b.type == "text")
            scope = "trong" if case.expect else "ngoài"
            print(f"[{'LLM tra' if used else 'LLM không tra'}|{scope}] {case.question}\n    {text}")
        print(f"=> {model}: LLM tự tra {searched}/{len(cases)} câu, code tra trước: {prefetch}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    main([a for a in args if not a.startswith("--")], prefetch="--no-prefetch" not in args)
