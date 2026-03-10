"""Agent that contextualizes risk signals extracted from operational data."""

from __future__ import annotations

from typing import List

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.llm import build_llm
from app.services.risk_engine import extract_risks


class RiskIdentificationAgent:
    """Summarize structured risk signals with LLM reasoning."""

    def __init__(self) -> None:
        self.llm = build_llm()
        self.prompt = ChatPromptTemplate.from_template(
            """
            You are a proactive risk analyst. Summarize the following risk findings
            grouped by severity. Highlight systemic issues and recommend next steps
            in 3-4 concise sentences.

            Findings:
            {findings}
            """
        )
        self.parser = StrOutputParser()

    def discover(self, data: List[str]) -> dict:
        risks = extract_risks(data)
        summary = self._summarize(risks)
        return {"risks": risks, "summary": summary}

    def _summarize(self, risks: List[dict]) -> str:
        serialized = []
        for item in risks:
            serialized.append(
                f"- {item['risk']} (impact: {item['impact']}, likelihood: {item['likelihood']}), "
                f"signals: {', '.join(item['signals'])}"
            )
        findings_text = "\n".join(serialized) if serialized else "No risks detected."
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({"findings": findings_text})
