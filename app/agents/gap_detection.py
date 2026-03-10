"""Agent responsible for compliance gap detection."""

from __future__ import annotations

from typing import Dict, List

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.llm import build_llm
from app.services.vector_store import FrameworkVectorStore, get_vector_store


class ComplianceGapAgent:
    """Analyze policy text against framework controls to highlight gaps."""

    def __init__(
        self,
        vector_store: FrameworkVectorStore | None = None,
        similarity_threshold: float = 0.35,
    ) -> None:
        self.vector_store = vector_store or get_vector_store()
        self.similarity_threshold = similarity_threshold
        self.llm = build_llm()
        self.prompt = ChatPromptTemplate.from_template(
            """
            You are a compliance auditor. Given the following context, explain whether the policy adequately
            covers the controls and highlight the risks for missing items.

            Framework: {framework}
            Policy excerpt:
            {policy}

            Controls detected: {controls_detected}
            Missing controls: {missing_controls}
            Risk level: {risk_level}

            Provide a concise explanation (4-6 sentences) referencing the controls.
            """
        )
        self.parser = StrOutputParser()

    def analyze(self, policy: str, framework: str) -> Dict[str, List[str] | str]:
        framework = framework.upper()
        matches = self.vector_store.similarity_scores(framework, policy, limit=6)
        detected = [control for control, score in matches if score >= self.similarity_threshold]
        detected_titles = [f"{c['control_id']}: {c['title']}" for c in detected]

        all_controls = self.vector_store.get_controls(framework)
        missing = [c for c in all_controls if c["control_id"] not in {d["control_id"] for d in detected}]
        missing_titles = [f"{c['control_id']}: {c['title']}" for c in missing]
        risk_level = self._assign_risk(len(missing))

        reasoning = self._reason(policy, framework, detected_titles, missing_titles, risk_level)
        return {
            "controls_detected": detected_titles,
            "missing_controls": missing_titles,
            "risk_level": risk_level,
            "reasoning": reasoning,
        }

    @staticmethod
    def _assign_risk(missing_count: int) -> str:
        if missing_count >= 3:
            return "HIGH"
        if missing_count == 2:
            return "MEDIUM"
        if missing_count == 1:
            return "LOW"
        return "LOW"

    def _reason(
        self,
        policy: str,
        framework: str,
        detected: List[str],
        missing: List[str],
        risk: str,
    ) -> str:
        chain = self.prompt | self.llm | self.parser
        return chain.invoke(
            {
                "policy": policy,
                "framework": framework,
                "controls_detected": "\n".join(detected) or "None",
                "missing_controls": "\n".join(missing) or "None",
                "risk_level": risk,
            }
        )
