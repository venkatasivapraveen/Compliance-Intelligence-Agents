"""Local smoke test with stubbed LLM and vector store to avoid external calls."""

from __future__ import annotations

import json
from typing import Dict, List, Tuple

from fastapi.testclient import TestClient
from langchain_core.language_models.fake import FakeListLLM

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agents import evidence_validation, gap_detection, risk_identification


class DummyVectorStore:
    def __init__(self) -> None:
        self.controls: Dict[str, List[Dict[str, str]]] = {
            "NIST": [
                {
                    "control_id": "AC-1",
                    "title": "Access Control Policy",
                    "description": "Establish and review access control policies",
                    "framework": "NIST",
                    "keywords": ["access", "policy", "review"],
                },
                {
                    "control_id": "AC-2",
                    "title": "Account Management",
                    "description": "Manage system accounts with approvals",
                    "framework": "NIST",
                    "keywords": ["accounts", "approvals"],
                },
            ]
        }

    def similarity_scores(
        self, framework: str, query: str, limit: int | None = None
    ) -> List[Tuple[Dict[str, str], float]]:
        key = framework.upper()
        control = self.controls[key][0]
        return [(control, 0.92)]

    def get_controls(self, framework: str) -> List[Dict[str, str]]:
        return self.controls[framework.upper()]

    def find_best_control(self, query: str) -> Tuple[Dict[str, str], float]:
        control = self.controls["NIST"][0]
        return control, 0.9


def make_fake_llm() -> FakeListLLM:
    return FakeListLLM(responses=["Stub reasoning"] * 50)


dummy_store = DummyVectorStore()

gap_detection.build_llm = lambda provider=None: make_fake_llm()
gap_detection.get_vector_store = lambda: dummy_store

evidence_validation.build_llm = lambda provider=None: make_fake_llm()
evidence_validation.get_vector_store = lambda: dummy_store

risk_identification.build_llm = lambda provider=None: make_fake_llm()

import app.api.routes as routes  # noqa: E402  (ensures patched deps in effect)
from importlib import reload

reload(routes)

import app.main as main  # noqa: E402

client = TestClient(main.app)

responses = {
    "gap": client.post(
        "/compliance/gap-analysis",
        json={
            "policy": "We enforce MFA and review access quarterly.",
            "framework": "NIST",
        },
    ).json(),
    "evidence": client.post(
        "/evidence/validate",
        json={
            "control": "Implement MFA for all privileged accounts",
            "evidence": "Audit logs showing quarterly MFA review",
        },
    ).json(),
    "risk": client.post(
        "/risk/discover",
        json={"data": ["Patch deployment delay", "Multiple failed login attempts"]},
    ).json(),
}

print(json.dumps(responses, indent=2))
