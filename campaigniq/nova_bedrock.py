"""Bounded Amazon Nova multimodal calls through AWS Bedrock Converse API.

Nova is an interpretation assistant, not the source of truth for numeric metrics,
eligibility, spend caps or allocation arithmetic. Keep AWS credentials in the
standard AWS credential chain / environment; never put keys in source control.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


class NovaBedrockClient:
    def __init__(self, model_id: str | None = None, region: str | None = None):
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("Install boto3: pip install boto3") from exc
        self.model_id = model_id or os.getenv("BEDROCK_MODEL_ID", "us.amazon.nova-2-lite-v1:0")
        self.region = region or os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        self.client = boto3.client("bedrock-runtime", region_name=self.region)

    def _converse(self, content: list[dict[str, Any]], max_tokens: int = 900) -> str:
        response = self.client.converse(
            modelId=self.model_id,
            messages=[{"role": "user", "content": content}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": 0.1, "topP": 0.9},
        )
        blocks = response.get("output", {}).get("message", {}).get("content", [])
        text = "\n".join(block["text"] for block in blocks if "text" in block)
        if not text:
            raise RuntimeError("Bedrock returned no text content.")
        return text

    def analyze_creative(self, image_path: str, context: dict | None = None) -> dict:
        path = Path(image_path)
        suffix = path.suffix.lower().lstrip(".")
        if suffix not in {"png", "jpg", "jpeg", "gif", "webp"}:
            raise ValueError("Creative image must be PNG, JPEG, GIF or WEBP.")
        fmt = "jpeg" if suffix in {"jpg", "jpeg"} else suffix
        prompt = {
            "task": "Describe the advertising creative for a marketing analyst.",
            "context": context or {},
            "rules": [
                "Only report details visible in the supplied creative.",
                "Do not infer campaign performance, audience demographics, spend or conversions.",
                "Mark uncertain text or visual interpretations as uncertain.",
                "Return one JSON object with keys: summary, visible_text, visual_elements, "
                "message_claims, call_to_action, uncertainty_notes.",
            ],
        }
        raw = self._converse([
            {"text": json.dumps(prompt, ensure_ascii=False)},
            {"image": {"format": fmt, "source": {"bytes": path.read_bytes()}}},
        ])
        return self._parse_json(raw)

    def summarize_evidence(self, evidence: dict, max_tokens: int = 1200) -> dict:
        prompt = {
            "task": "Explain the supplied verified campaign evidence for a decision analyst.",
            "evidence": evidence,
            "rules": [
                "Treat supplied evidence as the only source of facts.",
                "Do not calculate or invent metrics, IDs, dates, budgets or source references.",
                "Do not recommend spending on an ineligible or unverified placement.",
                "Return JSON with keys: findings, risks, follow_up_checks, concise_rationale.",
            ],
        }
        return self._parse_json(self._converse(
            [{"text": json.dumps(prompt, ensure_ascii=False, default=str)}], max_tokens
        ))

    @staticmethod
    def _parse_json(raw: str) -> dict:
        text = raw.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Nova response was not valid JSON: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError("Nova response must be a JSON object.")
        return value
