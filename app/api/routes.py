"""FastAPI routers for compliance workflows."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.agents.evidence_validation import EvidenceValidationAgent
from app.agents.gap_detection import ComplianceGapAgent
from app.agents.risk_identification import RiskIdentificationAgent
from app.models.api import (
    EvidenceValidationRequest,
    EvidenceValidationResponse,
    GapAnalysisRequest,
    GapAnalysisResponse,
    RiskDiscoveryRequest,
    RiskDiscoveryResponse,
)


router = APIRouter()

gap_agent = ComplianceGapAgent()
evidence_agent = EvidenceValidationAgent()
risk_agent = RiskIdentificationAgent()


@router.post(
    "/compliance/gap-analysis",
    response_model=GapAnalysisResponse,
    summary="Analyze policy text against a compliance framework",
)
def compliance_gap_analysis(payload: GapAnalysisRequest) -> GapAnalysisResponse:
    try:
        result = gap_agent.analyze(policy=payload.policy, framework=payload.framework)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return GapAnalysisResponse(**result)


@router.post(
    "/evidence/validate",
    response_model=EvidenceValidationResponse,
    summary="Validate evidence for a specific control",
)
def evidence_validate(payload: EvidenceValidationRequest) -> EvidenceValidationResponse:
    result = evidence_agent.validate(control=payload.control, evidence=payload.evidence)
    return EvidenceValidationResponse(**result)


@router.post(
    "/risk/discover",
    response_model=RiskDiscoveryResponse,
    summary="Discover risks across operational data streams",
)
def risk_discover(payload: RiskDiscoveryRequest) -> RiskDiscoveryResponse:
    result = risk_agent.discover(data=payload.data)
    return RiskDiscoveryResponse(**result)
