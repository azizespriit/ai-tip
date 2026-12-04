"""Async SMTP email notification service for critical threat alerts."""

from __future__ import annotations

import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any
from uuid import UUID

import aiosmtplib
import structlog
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import settings

logger = structlog.get_logger(__name__)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _severity_color(severity: str) -> str:
    return {
        "critical": "#DC2626",
        "high": "#EA580C",
        "medium": "#CA8A04",
        "low": "#16A34A",
    }.get(severity, "#6B7280")


def _epss_label(score: float | None) -> str:
    if score is None:
        return "N/A"
    if score >= 0.5:
        return f"{score:.2%} — Very High"
    if score >= 0.3:
        return f"{score:.2%} — High"
    if score >= 0.1:
        return f"{score:.2%} — Moderate"
    return f"{score:.2%} — Low"


class EmailNotificationService:
    """Sends HTML email alerts when a threat reaches critical severity."""

    async def send_critical_alert(
        self,
        *,
        recipient_email: str,
        recipient_name: str,
        article_title: str,
        article_url: str | None,
        severity_label: str,
        relevance_score: float,
        risk_score: float,
        cves: list[dict[str, Any]],
        remediation_content: str | None,
        score_explanation: str | None,
        article_id: UUID | None = None,
    ) -> bool:
        if not settings.smtp_enabled:
            logger.warning("email_notification_skipped", reason="SMTP disabled")
            return False

        template = _jinja_env.get_template("critical_alert.html")

        cve_rows = []
        for cve in cves[:10]:
            cve_rows.append({
                "cve_id": cve.get("cve_id", "N/A"),
                "cvss_score": cve.get("cvss_base_score"),
                "cvss_severity": (cve.get("cvss_severity") or "unknown").upper(),
                "cvss_color": _severity_color((cve.get("cvss_severity") or "").lower()),
                "epss_score": cve.get("epss_score"),
                "epss_label": _epss_label(cve.get("epss_score")),
                "epss_percentile": cve.get("epss_percentile"),
                "in_kev": cve.get("in_kev", False),
                "description": (cve.get("description") or "No description available.")[:300],
            })

        html_body = template.render(
            recipient_name=recipient_name,
            article_title=article_title,
            article_url=article_url,
            severity_label=severity_label.upper(),
            severity_color=_severity_color(severity_label.lower()),
            relevance_score=f"{relevance_score:.1f}",
            risk_score=f"{risk_score:.1f}",
            cves=cve_rows,
            has_cves=len(cve_rows) > 0,
            remediation_content=remediation_content,
            has_remediation=bool(remediation_content and remediation_content.strip()),
            score_explanation=score_explanation,
            has_explanation=bool(score_explanation and score_explanation.strip()),
            frontend_url=settings.cors_allow_origins.split(",")[0].strip() if settings.cors_allow_origins else "",
            article_id=str(article_id) if article_id else "",
            year="2026",
        )

        subject = f"[CRITICAL] Threat Alert — {article_title[:80]}"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
        msg["To"] = recipient_email
        msg["X-Priority"] = "1"
        msg["Importance"] = "high"

        plain_text = (
            f"CRITICAL THREAT ALERT\n\n"
            f"Threat: {article_title}\n"
            f"Severity: {severity_label.upper()}\n"
            f"Risk Score: {risk_score:.1f}/100 | Relevance Score: {relevance_score:.1f}/100\n\n"
        )
        if cve_rows:
            plain_text += "CVEs:\n"
            for c in cve_rows:
                plain_text += f"  - {c['cve_id']} (CVSS {c['cvss_score'] or 'N/A'})\n"
            plain_text += "\n"
        if remediation_content:
            plain_text += f"Remediation:\n{remediation_content}\n"

        msg.attach(MIMEText(plain_text, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        try:
            await aiosmtplib.send(
                msg,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                start_tls=settings.smtp_use_tls,
                username=settings.smtp_username,
                password=settings.smtp_password,
                timeout=30,
            )
            logger.info(
                "critical_alert_email_sent",
                recipient=recipient_email,
                article_title=article_title[:60],
                severity=severity_label,
            )
            return True

        except Exception as exc:
            logger.error(
                "critical_alert_email_failed",
                recipient=recipient_email,
                error=str(exc),
                article_title=article_title[:60],
            )
            return False

    async def send_critical_alert_fire_and_forget(self, **kwargs) -> None:
        """Schedule email sending without blocking the caller.

        Safe to call from both async contexts (creates a background task)
        and sync threads (runs a fresh event loop via asyncio.run).
        """
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.send_critical_alert(**kwargs))
        except RuntimeError:
            # No running loop — we are in a sync thread (e.g. Dramatiq worker).
            # asyncio.run() creates a dedicated event loop for this call.
            asyncio.run(self.send_critical_alert(**kwargs))
