"""Shared test fixtures/factories. No live network calls anywhere in tests
(docs/testing-strategy.md) -- every fixture here is either a literal, an
in-memory mock, or loaded from fixtures/ on disk."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from src.models.profile import (
    Activity,
    AnnualAccounts,
    Claim,
    CompanyProfile,
    EvidenceState,
    LegalIdentity,
    Leadership,
    OnlinePresence,
    RefreshMetadata,
)


def available_claim(
    value: str,
    source: str = "https://example.com/",
    retrieved_at: Optional[datetime] = None,
    reporting_period: Optional[str] = None,
    content_hash: Optional[str] = None,
    source_class: Optional[str] = None,
    extraction_method: Optional[str] = None,
    match_confidence: Optional[float] = None,
    linked_from: Optional[str] = None,
    effective_date: Optional[str] = None,
    evidence_span: Optional[str] = None,
) -> Claim:
    return Claim(
        value=value,
        state=EvidenceState.AVAILABLE,
        source=source,
        retrieved_at=retrieved_at or datetime(2026, 1, 1, tzinfo=timezone.utc),
        reporting_period=reporting_period,
        content_hash=content_hash,
        source_class=source_class,
        extraction_method=extraction_method,
        match_confidence=match_confidence,
        linked_from=linked_from,
        effective_date=effective_date,
        evidence_span=evidence_span,
    )


def unavailable_claim(state: EvidenceState = EvidenceState.NOT_AVAILABLE) -> Claim:
    return Claim(value=None, state=state, source=None, retrieved_at=None, reporting_period=None)


def make_profile(
    org_number: str = "923609016",
    run_timestamp: Optional[datetime] = None,
    legal_name: Optional[Claim] = None,
    public_brand: Optional[Claim] = None,
    official_site: Optional[Claim] = None,
    annual_latest: Optional[Claim] = None,
    annual_history: Optional[list[Claim]] = None,
    leaders: Optional[list[Claim]] = None,
    workplaces: Optional[list[Claim]] = None,
    company_profiles: Optional[list[Claim]] = None,
    hiring_signals: Optional[list[Claim]] = None,
    dated_activity: Optional[list[Claim]] = None,
    is_first_run: bool = True,
    previous_run_timestamp: Optional[datetime] = None,
    material_changes: Optional[list[str]] = None,
) -> CompanyProfile:
    ts = run_timestamp or datetime(2026, 1, 1, tzinfo=timezone.utc)
    legal_name = legal_name or unavailable_claim()
    official_site = official_site or unavailable_claim()
    annual_latest = annual_latest or unavailable_claim()

    return CompanyProfile(
        org_number=org_number,
        run_timestamp=ts,
        legal_identity=LegalIdentity(legal_name=legal_name, public_brand=public_brand or unavailable_claim()),
        annual_accounts=AnnualAccounts(latest=annual_latest, history=annual_history or []),
        leadership=Leadership(leaders=leaders or [], workplaces=workplaces or []),
        online_presence=OnlinePresence(official_site=official_site, company_profiles=company_profiles or []),
        activity=Activity(hiring_signals=hiring_signals or [], dated_activity=dated_activity or []),
        evidence_log=[],
        refresh_metadata=RefreshMetadata(
            previous_run_timestamp=previous_run_timestamp,
            material_changes=material_changes or [],
            is_first_run=is_first_run,
        ),
    )


import pytest


@pytest.fixture(autouse=True)
def no_live_dns(monkeypatch):
    """Tests never touch the network, DNS included: no name resolves unless a test
    passes its own resolver to keyless_candidates."""
    monkeypatch.setattr("src.pipeline.keyless_sites.dns_resolves", lambda host: False)


@pytest.fixture(autouse=True)
def _no_real_search_keys(monkeypatch):
    """Search keys exported in the developer's shell must not change what a test does.
    A test that needs a key sets a fake one itself."""
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.delenv("PARALLEL_API_KEY", raising=False)


def brreg_accounts_response(request, filings):
    """What Regnskapsregisteret answers for `request`, given all of a company's `filings`:
    it filters by the `regnskapstype` and `år` (year the period ends) query parameters, and
    answers 404 when a filter matches nothing -- as the live API does."""
    import json as _json
    from urllib.parse import parse_qs, urlsplit

    import httpx as _httpx

    if isinstance(filings, str):
        filings = _json.loads(filings)
    query = parse_qs(urlsplit(str(request.url)).query)
    kind = query.get("regnskapstype", [None])[0]
    year = query.get("år", [None])[0]
    matching = [
        f for f in filings
        if (kind is None or f.get("regnskapstype", "SELSKAP") == kind)
        and (year is None or str((f.get("regnskapsperiode") or {}).get("tilDato", ""))[:4] == year)
    ]
    if not matching and (kind or year):
        return _httpx.Response(404)
    return _httpx.Response(200, text=_json.dumps(matching))


@pytest.fixture(autouse=True)
def _clear_registry_pause():
    """The registry "slow down" pause is shared process-wide: never let one test's pause leak."""
    from src.pipeline import brreg_throttle

    brreg_throttle.reset()
    yield
    brreg_throttle.reset()
