"""Pydantic schemas for the Shuffle webhook payload."""

from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# $exec – alert context
# ---------------------------------------------------------------------------

class AlertSource(BaseModel):
    count: int
    source: str


class AlertEntry(BaseModel):
    sources: List[AlertSource] = Field(default_factory=list)
    count: int
    user: str


class ExecPayload(BaseModel):
    alerts: List[AlertEntry] = Field(default_factory=list)
    triggered_time: str
    watch_id: str
    threshold: int
    window: str


# ---------------------------------------------------------------------------
# alert – Elastic Watcher / generic alert shape
# ---------------------------------------------------------------------------

class ElasticAlert(BaseModel):
    timestamp: Optional[str] = None
    rule_id: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None
    attacker_ip: Optional[str] = None
    target_ip: Optional[str] = None
    request_url: Optional[str] = None
    mitre_technique: Optional[str] = None

    model_config = {"extra": "allow"}


# ---------------------------------------------------------------------------
# parse_ioc – IOC extraction result
# ---------------------------------------------------------------------------

class ParsedIOC(BaseModel):
    data: str
    data_type: str
    is_private_ip: Optional[bool] = None


# ---------------------------------------------------------------------------
# AbuseIPDB report structures
# ---------------------------------------------------------------------------

class AbuseIPDBTaxonomy(BaseModel):
    level: str
    namespace: str
    predicate: str
    value: Any


class AbuseIPDBSummary(BaseModel):
    taxonomies: List[AbuseIPDBTaxonomy] = Field(default_factory=list)


class AbuseIPDBDataEntry(BaseModel):
    ipAddress: Optional[str] = None
    isPublic: Optional[bool] = None
    ipVersion: Optional[int] = None
    isWhitelisted: Optional[Any] = None
    abuseConfidenceScore: Optional[int] = None
    countryCode: Optional[str] = None
    usageType: Optional[str] = None
    isp: Optional[str] = None
    domain: Optional[str] = None
    isTor: Optional[bool] = None
    countryName: Optional[str] = None
    totalReports: Optional[int] = None
    numDistinctUsers: Optional[int] = None
    lastReportedAt: Optional[str] = None


class AbuseIPDBValueEntry(BaseModel):
    data: Optional[AbuseIPDBDataEntry] = None
    categories_strings: List[str] = Field(default_factory=list)
    reporting_countries: List[str] = Field(default_factory=list)


class AbuseIPDBFull(BaseModel):
    values: List[AbuseIPDBValueEntry] = Field(default_factory=list)


class AbuseIPDBReport(BaseModel):
    summary: Optional[AbuseIPDBSummary] = None
    full: Optional[AbuseIPDBFull] = None
    success: Optional[bool] = None
    artifacts: List[Any] = Field(default_factory=list)
    operations: List[Any] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# $disable_user_ (AbuseIPDB analyzer job from TheHive)
# ---------------------------------------------------------------------------

class DisableUserBody(BaseModel):
    organization: Optional[str] = None
    status: Optional[str] = None
    data: Optional[str] = None
    dataType: Optional[str] = None
    analyzerName: Optional[str] = None
    analyzerDefinitionId: Optional[str] = None
    workerName: Optional[str] = None
    id: Optional[str] = None
    date: Optional[int] = None
    startDate: Optional[int] = None
    endDate: Optional[int] = None
    createdAt: Optional[int] = None
    updatedAt: Optional[int] = None
    createdBy: Optional[str] = None
    updatedBy: Optional[str] = None
    report: Optional[AbuseIPDBReport] = None


class DisableUserResult(BaseModel):
    status: int
    body: Optional[DisableUserBody] = None
    url: Optional[str] = None
    success: Optional[bool] = None


# ---------------------------------------------------------------------------
# $shuffle_tools_1 – SSH command result
# ---------------------------------------------------------------------------

class ShuffleToolsResult(BaseModel):
    success: Optional[str] = None
    output: Optional[str] = None
    error_logs: Optional[str] = None


# ---------------------------------------------------------------------------
# $iris_v2_1 – IRIS case creation result
# ---------------------------------------------------------------------------

class IrisCaseData(BaseModel):
    case_name: Optional[str] = None
    case_description: Optional[str] = None
    case_soc_id: Optional[str] = None
    case_id: Optional[int] = None
    severity_id: Optional[int] = None
    status_id: Optional[int] = None
    open_date: Optional[str] = None
    close_date: Optional[str] = None
    case_uuid: Optional[str] = None
    user_id: Optional[int] = None
    owner_id: Optional[int] = None


class IrisCaseBody(BaseModel):
    status: Optional[str] = None
    message: Optional[str] = None
    data: Optional[IrisCaseData] = None


class IrisV2Result(BaseModel):
    status: int
    body: Optional[IrisCaseBody] = None
    url: Optional[str] = None
    success: Optional[bool] = None


# ---------------------------------------------------------------------------
# Top-level Shuffle webhook payload
# ---------------------------------------------------------------------------

class ShuffleWebhookPayload(BaseModel):
    exec: Optional[ExecPayload] = Field(None, alias="$exec")
    change_me: Optional[Any] = Field(None, alias="$change_me")
    http_1: Optional[Any] = Field(None, alias="$http_1")
    disable_user: Optional[DisableUserResult] = Field(None, alias="$disable_user_")
    shuffle_tools_1: Optional[List[ShuffleToolsResult]] = Field(
        None, alias="$shuffle_tools_1"
    )
    iris_v2_1: Optional[IrisV2Result] = Field(None, alias="$iris_v2_1")
    alert: Optional[ElasticAlert] = None
    # Endpoint/malware scan shape
    ip_addresses: Optional[List[str]] = None
    malware_signature: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_exec_shape(cls, data: Any) -> Any:
        """Accept Shuffle runtime-argument shape and normalize it to `$exec`."""
        if not isinstance(data, dict):
            return data
        if "$exec" in data or "exec" in data:
            return data

        exec_keys = {"alerts", "triggered_time", "watch_id", "threshold", "window"}
        if exec_keys.issubset(data.keys()):
            normalized = dict(data)
            normalized["$exec"] = {key: normalized.pop(key) for key in exec_keys}
            return normalized
        return data

    model_config = {"populate_by_name": True, "extra": "allow"}


class ShuffleEventOut(BaseModel):
    """Stored event returned to the frontend."""

    id: int
    received_at: str
    payload: dict
