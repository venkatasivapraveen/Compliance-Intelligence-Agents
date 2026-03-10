"""Agent to validate evidence quality against compliance controls."""

from __future__ import annotations

from typing import Dict, List, Tuple

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.llm import build_llm
from app.services.vector_store import FrameworkVectorStore, get_vector_store


class EvidenceValidationAgent:
    """Score evidence quality and explain coverage gaps."""

    def __init__(
        self,
        vector_store: FrameworkVectorStore | None = None,
        adequacy_threshold: float = 0.65,
        partial_threshold: float = 0.4,
    ) -> None:
        self.vector_store = vector_store or get_vector_store()
        self.adequacy_threshold = adequacy_threshold
        self.partial_threshold = partial_threshold
        self.llm = build_llm()
        self.prompt = ChatPromptTemplate.from_template(
            """
            You are a compliance assurance expert. Review the control, the provided evidence,
            the closest known framework control, a coverage score, and the missing concepts.

            Control to validate:
            {input_control}

            Evidence provided:
            {evidence}

            Closest catalog control:
            {catalog_control}

            Coverage score: {coverage_score}
            Missing concepts: {missing_keywords}
            Classification: {status}

            Provide a concise assessment (3-4 sentences) that states whether the evidence
            sufficiently supports the control, references any missing items, and suggests remediations.
            """
        )
        self.parser = StrOutputParser()

    def validate(self, control: str, evidence: str) -> Dict[str, object]:
        keywords, missing, coverage = self._analyze_keywords(control, evidence)
        status, confidence = self._classify(coverage)
        catalog_control = self._nearest_control_summary(control)
        reasoning = self._reason(
            control, evidence, catalog_control, coverage, missing, status
        )
        gaps = [f"Missing concept: {kw}" for kw in missing]

        return {
            "status": status,
            "gaps": gaps,
            "confidence": round(confidence, 2),
            "reasoning": reasoning,
        }

    def _nearest_control_summary(self, control: str) -> str:
        match = self.vector_store.find_best_control(control)
        if not match:
            return "No close catalog control found."
        control_doc, score = match
        return (
            f"{control_doc['framework']} {control_doc['control_id']} - "
            f"{control_doc['title']} ({score:.2f} similarity): {control_doc['description']}"
        )

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        tokens = [
            token.lower()
            for token in text.replace("/", " ").replace(",", " ").split()
            if len(token) > 4
        ]
        return list(dict.fromkeys(tokens))

    def _analyze_keywords(
        self, control: str, evidence: str
    ) -> Tuple[List[str], List[str], float]:
        control_keywords = self._tokenize(control)
        evidence_tokens = set(self._tokenize(evidence))
        if not control_keywords:
            return [], [], 0.0
        matched = [kw for kw in control_keywords if kw in evidence_tokens]
        missing = [kw for kw in control_keywords if kw not in evidence_tokens]
        coverage = len(matched) / len(control_keywords)
        return matched, missing, coverage

    def _classify(self, coverage: float) -> Tuple[str, float]:
        if coverage >= self.adequacy_threshold:
            return "ADEQUATE", min(1.0, 0.8 + coverage / 5)
        if coverage >= self.partial_threshold:
            return "PARTIAL", 0.6 + coverage / 4
        return "INSUFFICIENT", 0.4 + coverage / 5

    def _reason(
        self,
        input_control: str,
        evidence: str,
        catalog_control: str,
        coverage: float,
        missing_keywords: List[str],
        status: str,
    ) -> str:
        chain = self.prompt | self.llm | self.parser
        missing = ", ".join(missing_keywords) or "None"
        return chain.invoke(
            {
                "input_control": input_control,
                "evidence": evidence,
                "catalog_control": catalog_control,
                "coverage_score": f"{coverage:.2f}",
                "missing_keywords": missing,
                "status": status,
            }
        )
