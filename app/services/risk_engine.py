"""Rule-based risk signal extraction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List


@dataclass
class RiskRule:
    keywords: List[str]
    risk: str
    impact: str
    likelihood: str
    description: str

    def matches(self, text: str) -> bool:
        lowered = text.lower()
        return all(keyword in lowered for keyword in self.keywords)


RISK_RULES: List[RiskRule] = [
    RiskRule(
        keywords=["patch", "delay"],
        risk="Delayed vulnerability remediation",
        impact="HIGH",
        likelihood="MEDIUM",
        description="Critical patches delayed, increasing exposure window.",
    ),
    RiskRule(
        keywords=["failed", "login"],
        risk="Potential brute force attack",
        impact="MEDIUM",
        likelihood="HIGH",
        description="Multiple failed logins indicate brute force attempts.",
    ),
    RiskRule(
        keywords=["service", "outage"],
        risk="Third-party service outage",
        impact="MEDIUM",
        likelihood="MEDIUM",
        description="Vendors outages threaten availability commitments.",
    ),
    RiskRule(
        keywords=["ransomware"],
        risk="Ransomware activity",
        impact="HIGH",
        likelihood="HIGH",
        description="Indicators of ransomware in environment.",
    ),
]


def extract_risks(data: Iterable[str]) -> List[dict]:
    findings: List[dict] = []
    for entry in data:
        entry_lower = entry.lower()
        matched = False
        for rule in RISK_RULES:
            if rule.matches(entry_lower):
                findings.append(
                    {
                        "risk": rule.risk,
                        "impact": rule.impact,
                        "likelihood": rule.likelihood,
                        "signals": [entry.strip(), rule.description],
                    }
                )
                matched = True
        if not matched:
            findings.append(
                {
                    "risk": "Unclassified risk",
                    "impact": "LOW",
                    "likelihood": "LOW",
                    "signals": [entry.strip()],
                }
            )
    return findings
