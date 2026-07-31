"""법률 사건 보고서 5단계 파이프라인 (ingest → ledger → law → content → validate)."""

from app.services.legal_pipeline.pipeline import run_legal_report_pipeline

__all__ = ["run_legal_report_pipeline"]
