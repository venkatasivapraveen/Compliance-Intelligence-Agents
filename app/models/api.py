"""Pydantic request/response models for API endpoints."""

from typing import List, Optional

from pydantic import BaseModel, Field


class GapAnalysisRequest(BaseModel):
    policy: str = Field(..., description="Raw policy text to analyze")
    framework: str = Field(..., description="Framework identifier (e.g., NIST, ISO27001)")


class GapAnalysisResponse(BaseModel):
    controls_detected: List[str]
    missing_controls: List[str]
    risk_level: str
    reasoning: str


class EvidenceValidationRequest(BaseModel):
    control: str = Field(..., description="Control statement to validate")
    evidence: str = Field(..., description="Evidence text or description")


class EvidenceValidationResponse(BaseModel):
    status: str
    gaps: List[str]
    confidence: float
    reasoning: str


class RiskDiscoveryRequest(BaseModel):
    data: List[str] = Field(..., description="Operational or intel data to scan for risks")


class RiskItem(BaseModel):
    risk: str
    impact: str
    likelihood: str
    signals: List[str]


class RiskDiscoveryResponse(BaseModel):
    risks: List[RiskItem]
    summary: Optional[str] = None
