#!/usr/bin/env python3
"""
CTI Pipeline Diagnostic Script
===============================
Inspects ALL tables involved in the 5-stage pipeline to surface:
  - Where articles are stuck (raw, cleaned, extracted, enriched)
  - Why Stage 2 cleaning has low throughput
  - Dead-letter queue entries and error patterns
  - Worker queue health (Redis)
  - Recovery service effectiveness
  - Rejection/degradation patterns

Usage (from backend/):
    python -m scripts.diagnose_pipeline
    # or
    python scripts/diagnose_pipeline.py
"""

from __future__ import annotations

import os
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta

# ---------------------------------------------------------------------------
# Bootstrap — make sure app imports resolve
# ---------------------------------------------------------------------------
_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

os.environ.setdefault("ENVIRONMENT", "development")

from sqlalchemy import create_engine, func, select, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402

# ---------------------------------------------------------------------------
# DB connection (sync, read-only diagnostics)
# ---------------------------------------------------------------------------
_db_url = settings.database_url.replace("+psycopg", "+psycopg2", 1) if "+psycopg" in settings.database_url else settings.database_url
# fallback: use raw psycopg if psycopg2 not available
try:
    engine = create_engine(_db_url, echo=False)
    with engine.connect() as _conn:
        _conn.execute(text("SELECT 1"))
except Exception:
    _db_url = settings.database_url
    engine = create_engine(_db_url, echo=False)


DIVIDER = "=" * 78
SUB_DIVIDER = "-" * 78
NOW = datetime.now(UTC)


def section(title: str) -> None:
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def subsection(title: str) -> None:
    print(f"\n  {SUB_DIVIDER}")
    print(f"  {title}")
    print(f"  {SUB_DIVIDER}")


# ===================================================================
# 1. ARTICLE STATUS DISTRIBUTION
# ===================================================================
def diagnose_article_statuses(db: Session) -> None:
    section("1. ARTICLE STATUS DISTRIBUTION")

    rows = db.execute(text("""
        SELECT status, COUNT(*) AS cnt
        FROM cti_articles
        GROUP BY status
        ORDER BY cnt DESC
    """)).fetchall()

    total = sum(r[1] for r in rows)
    print(f"\n  Total articles: {total}\n")
    print(f"  {'Status':<16} {'Count':>8} {'%':>8}")
    print(f"  {'------':<16} {'-----':>8} {'--':>8}")
    for status, cnt in rows:
        pct = (cnt / total * 100) if total else 0
        marker = " <<<" if status in ("raw", "cleaned", "extracted", "enriched") and pct > 20 else ""
        print(f"  {status:<16} {cnt:>8} {pct:>7.1f}%{marker}")


# ===================================================================
# 2. STUCK ARTICLES — AGE ANALYSIS
# ===================================================================
def diagnose_stuck_articles(db: Session) -> None:
    section("2. STUCK ARTICLES — AGE ANALYSIS")

    for status in ("raw", "cleaned", "extracted", "enriched"):
        rows = db.execute(text(f"""
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE updated_at < NOW() - INTERVAL '30 minutes') AS stuck_30m,
                COUNT(*) FILTER (WHERE updated_at < NOW() - INTERVAL '2 hours')    AS stuck_2h,
                COUNT(*) FILTER (WHERE updated_at < NOW() - INTERVAL '24 hours')   AS stuck_24h,
                MIN(updated_at)  AS oldest,
                MAX(updated_at)  AS newest
            FROM cti_articles
            WHERE status = '{status}'
        """)).fetchone()

        if not rows or rows[0] == 0:
            continue

        total, s30, s2h, s24h, oldest, newest = rows
        print(f"\n  Status: {status.upper()}")
        print(f"    Total in this status:  {total}")
        print(f"    Stuck > 30 min:        {s30}  (recovery eligible)")
        print(f"    Stuck > 2 hours:       {s2h}  (likely broken)")
        print(f"    Stuck > 24 hours:      {s24h}  (definitely broken)")
        print(f"    Oldest:                {oldest}")
        print(f"    Newest:                {newest}")


# ===================================================================
# 3. RAW → CLEANED CONVERSION RATE
# ===================================================================
def diagnose_raw_to_cleaned(db: Session) -> None:
    section("3. RAW -> CLEANED CONVERSION FUNNEL")

    row = db.execute(text("""
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE status = 'raw')       AS raw,
            COUNT(*) FILTER (WHERE status = 'rejected')   AS rejected,
            COUNT(*) FILTER (WHERE status = 'failed')     AS failed,
            COUNT(*) FILTER (WHERE status = 'cleaned')    AS cleaned,
            COUNT(*) FILTER (WHERE status = 'extracted')  AS extracted,
            COUNT(*) FILTER (WHERE status = 'enriched')   AS enriched,
            COUNT(*) FILTER (WHERE status = 'embedded')   AS embedded
        FROM cti_articles
    """)).fetchone()

    total = row[0]
    if total == 0:
        print("\n  No articles found.")
        return

    raw, rejected, failed = row[1], row[2], row[3]
    cleaned, extracted, enriched, embedded = row[4], row[5], row[6], row[7]
    passed_clean = cleaned + extracted + enriched + embedded

    print(f"\n  Total articles ingested:       {total}")
    print(f"  Still in RAW:                  {raw}  ({raw/total*100:.1f}%)")
    print(f"  Rejected (quality gate):       {rejected}  ({rejected/total*100:.1f}%)")
    print(f"  Failed (errors):               {failed}  ({failed/total*100:.1f}%)")
    print(f"  Passed Stage 2 cleaning:       {passed_clean}  ({passed_clean/total*100:.1f}%)")
    print(f"  Reached EMBEDDED (end):        {embedded}  ({embedded/total*100:.1f}%)")

    if raw > 0:
        print(f"\n  !!! {raw} articles NEVER entered Stage 2 — dispatch likely failed")
    if rejected > total * 0.5:
        print(f"\n  !!! >50% rejection rate — check quality thresholds or HTML extraction")


# ===================================================================
# 4. REJECTION REASON BREAKDOWN
# ===================================================================
def diagnose_rejections(db: Session) -> None:
    section("4. REJECTION REASON BREAKDOWN")

    rows = db.execute(text("""
        SELECT
            COALESCE(rejection_reason, 'no_reason_recorded') AS reason,
            COUNT(*) AS cnt
        FROM cti_articles
        WHERE status = 'rejected'
        GROUP BY rejection_reason
        ORDER BY cnt DESC
    """)).fetchall()

    if not rows:
        print("\n  No rejected articles.")
        return

    total_rejected = sum(r[1] for r in rows)
    print(f"\n  Total rejected: {total_rejected}\n")
    print(f"  {'Rejection Reason':<50} {'Count':>8} {'%':>8}")
    print(f"  {'----------------':<50} {'-----':>8} {'--':>8}")
    for reason, cnt in rows:
        pct = cnt / total_rejected * 100
        print(f"  {reason:<50} {cnt:>8} {pct:>7.1f}%")


# ===================================================================
# 5. DEGRADATION REASONS (articles that passed but with issues)
# ===================================================================
def diagnose_degradations(db: Session) -> None:
    section("5. DEGRADATION / USABILITY ANALYSIS")

    rows = db.execute(text("""
        SELECT
            usability_decision,
            COUNT(*) AS cnt
        FROM cti_articles
        WHERE usability_decision IS NOT NULL
        GROUP BY usability_decision
        ORDER BY cnt DESC
    """)).fetchall()

    if rows:
        print(f"\n  {'Usability Decision':<20} {'Count':>8}")
        print(f"  {'------------------':<20} {'-----':>8}")
        for decision, cnt in rows:
            print(f"  {decision:<20} {cnt:>8}")

    # Top degradation reasons from JSONB
    subsection("Top degradation reasons (from JSONB)")
    rows = db.execute(text("""
        SELECT
            reason_elem::text AS reason,
            COUNT(*) AS cnt
        FROM cti_articles,
             LATERAL jsonb_array_elements_text(
                 CASE WHEN jsonb_typeof(degradation_reasons) = 'array'
                      THEN degradation_reasons
                      ELSE '[]'::jsonb END
             ) AS reason_elem
        WHERE degradation_reasons IS NOT NULL
          AND degradation_reasons != 'null'::jsonb
        GROUP BY reason_elem::text
        ORDER BY cnt DESC
        LIMIT 15
    """)).fetchall()

    if rows:
        print(f"\n  {'Degradation Reason':<40} {'Count':>8}")
        print(f"  {'------------------':<40} {'-----':>8}")
        for reason, cnt in rows:
            print(f"  {reason:<40} {cnt:>8}")
    else:
        print("\n  No degradation reasons recorded (or column uses different format).")


# ===================================================================
# 6. QUALITY SCORE DISTRIBUTION
# ===================================================================
def diagnose_quality_scores(db: Session) -> None:
    section("6. QUALITY COMPOSITE SCORE DISTRIBUTION")

    row = db.execute(text("""
        SELECT
            COUNT(*) FILTER (WHERE quality_composite_score IS NOT NULL)       AS has_score,
            AVG(quality_composite_score)                                       AS avg_score,
            PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY quality_composite_score) AS p25,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY quality_composite_score) AS p50,
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY quality_composite_score) AS p75,
            COUNT(*) FILTER (WHERE quality_composite_score < 0.35)            AS below_degraded,
            COUNT(*) FILTER (WHERE quality_composite_score >= 0.35 AND quality_composite_score < 0.65) AS degraded_range,
            COUNT(*) FILTER (WHERE quality_composite_score >= 0.65)           AS usable_range
        FROM cti_articles
        WHERE quality_composite_score IS NOT NULL
    """)).fetchone()

    if not row or row[0] == 0:
        print("\n  No quality scores recorded yet.")
        return

    has_score, avg, p25, p50, p75, below, degraded, usable = row
    print(f"\n  Articles with scores: {has_score}")
    print(f"  Average:              {avg:.3f}")
    print(f"  P25 / P50 / P75:     {p25:.3f} / {p50:.3f} / {p75:.3f}")
    print(f"  Below 0.35 (reject):  {below}")
    print(f"  0.35–0.65 (degraded): {degraded}")
    print(f"  >= 0.65 (usable):     {usable}")

    if avg and avg < 0.5:
        print(f"\n  !!! Low average score ({avg:.3f}) — HTML extraction may be failing")


# ===================================================================
# 7. EXTRACTION METHOD SUCCESS RATES
# ===================================================================
def diagnose_extraction_methods(db: Session) -> None:
    section("7. EXTRACTION METHOD BREAKDOWN")

    rows = db.execute(text("""
        SELECT
            COALESCE(extraction_method, 'none/not_reached') AS method,
            COUNT(*) AS cnt,
            AVG(quality_composite_score) AS avg_score,
            AVG(word_count) AS avg_words
        FROM cti_articles
        GROUP BY extraction_method
        ORDER BY cnt DESC
    """)).fetchall()

    print(f"\n  {'Method':<25} {'Count':>8} {'Avg Score':>12} {'Avg Words':>12}")
    print(f"  {'------':<25} {'-----':>8} {'---------':>12} {'---------':>12}")
    for method, cnt, avg_score, avg_words in rows:
        score_str = f"{avg_score:.3f}" if avg_score else "N/A"
        words_str = f"{avg_words:.0f}" if avg_words else "N/A"
        print(f"  {method:<25} {cnt:>8} {score_str:>12} {words_str:>12}")


# ===================================================================
# 8. CONTENT KIND DISTRIBUTION
# ===================================================================
def diagnose_content_kinds(db: Session) -> None:
    section("8. CONTENT KIND DISTRIBUTION")

    rows = db.execute(text("""
        SELECT
            COALESCE(content_kind, 'null/not_classified') AS kind,
            COUNT(*) AS cnt,
            COUNT(*) FILTER (WHERE status = 'rejected') AS rejected_cnt
        FROM cti_articles
        GROUP BY content_kind
        ORDER BY cnt DESC
    """)).fetchall()

    print(f"\n  {'Content Kind':<30} {'Total':>8} {'Rejected':>10} {'Rej %':>8}")
    print(f"  {'------------':<30} {'-----':>8} {'--------':>10} {'-----':>8}")
    for kind, cnt, rej in rows:
        rej_pct = (rej / cnt * 100) if cnt else 0
        print(f"  {kind:<30} {cnt:>8} {rej:>10} {rej_pct:>7.1f}%")


# ===================================================================
# 9. RAW ARTIFACT FETCH RESULTS
# ===================================================================
def diagnose_raw_artifacts(db: Session) -> None:
    section("9. RAW ARTIFACT FETCH STATUS (Stage 1 output)")

    rows = db.execute(text("""
        SELECT
            fetch_status,
            COUNT(*) AS cnt
        FROM cti_raw_artifacts
        GROUP BY fetch_status
        ORDER BY cnt DESC
    """)).fetchall()

    total = sum(r[1] for r in rows)
    print(f"\n  Total artifacts: {total}\n")
    print(f"  {'Fetch Status':<16} {'Count':>8} {'%':>8}")
    print(f"  {'------------':<16} {'-----':>8} {'--':>8}")
    for status, cnt in rows:
        pct = cnt / total * 100 if total else 0
        print(f"  {status:<16} {cnt:>8} {pct:>7.1f}%")

    # Rejection reasons for failed/rejected artifacts
    subsection("Artifact rejection reasons")
    rows = db.execute(text("""
        SELECT
            COALESCE(rejection_reason, 'no_reason') AS reason,
            COUNT(*) AS cnt
        FROM cti_raw_artifacts
        WHERE fetch_status IN ('rejected', 'failed')
        GROUP BY rejection_reason
        ORDER BY cnt DESC
        LIMIT 15
    """)).fetchall()

    if rows:
        print(f"\n  {'Reason':<40} {'Count':>8}")
        print(f"  {'------':<40} {'-----':>8}")
        for reason, cnt in rows:
            print(f"  {reason:<40} {cnt:>8}")

    # Dispatch flag check
    subsection("Stage 2 dispatch flag")
    row = db.execute(text("""
        SELECT
            COUNT(*) AS total_success,
            COUNT(*) FILTER (WHERE dispatch_to_stage2 = TRUE)  AS dispatched,
            COUNT(*) FILTER (WHERE dispatch_to_stage2 = FALSE) AS not_dispatched
        FROM cti_raw_artifacts
        WHERE fetch_status = 'success'
    """)).fetchone()

    if row:
        print(f"\n  Successful fetches:     {row[0]}")
        print(f"  Dispatched to Stage 2:  {row[1]}")
        print(f"  NOT dispatched:         {row[2]}")
        if row[2] > 0:
            print(f"\n  !!! {row[2]} successful fetches were NEVER dispatched to Stage 2!")


# ===================================================================
# 10. DEAD LETTER QUEUE
# ===================================================================
def diagnose_dead_letters(db: Session) -> None:
    section("10. DEAD LETTER QUEUE")

    rows = db.execute(text("""
        SELECT
            stage,
            error_type,
            resolved,
            COUNT(*) AS cnt
        FROM pipeline_dead_letters
        GROUP BY stage, error_type, resolved
        ORDER BY cnt DESC
        LIMIT 20
    """)).fetchall()

    if not rows:
        print("\n  Dead letter queue is empty (good).")
        return

    total_unresolved = db.execute(text(
        "SELECT COUNT(*) FROM pipeline_dead_letters WHERE resolved = FALSE"
    )).scalar() or 0

    print(f"\n  Unresolved dead letters: {total_unresolved}\n")
    print(f"  {'Stage':<20} {'Error Type':<30} {'Resolved':>10} {'Count':>8}")
    print(f"  {'-----':<20} {'----------':<30} {'--------':>10} {'-----':>8}")
    for stage, err_type, resolved, cnt in rows:
        print(f"  {stage:<20} {err_type:<30} {str(resolved):>10} {cnt:>8}")

    # Recent dead letter messages
    subsection("Last 10 dead letter error messages")
    rows = db.execute(text("""
        SELECT stage, error_type, LEFT(error_message, 120), created_at
        FROM pipeline_dead_letters
        WHERE resolved = FALSE
        ORDER BY created_at DESC
        LIMIT 10
    """)).fetchall()

    for stage, err, msg, ts in rows:
        print(f"\n  [{ts}] {stage} / {err}")
        print(f"    {msg}")


# ===================================================================
# 11. INGESTION JOB HEALTH
# ===================================================================
def diagnose_ingestion_jobs(db: Session) -> None:
    section("11. INGESTION JOB HEALTH")

    rows = db.execute(text("""
        SELECT
            job_type,
            status,
            COUNT(*) AS cnt
        FROM ingestion_jobs
        GROUP BY job_type, status
        ORDER BY job_type, status
    """)).fetchall()

    print(f"\n  {'Job Type':<20} {'Status':<16} {'Count':>8}")
    print(f"  {'--------':<20} {'------':<16} {'-----':>8}")
    for jt, st, cnt in rows:
        marker = " <<<" if st == "running" else ""
        print(f"  {jt:<20} {st:<16} {cnt:>8}{marker}")

    # Stuck running jobs
    stuck = db.execute(text("""
        SELECT id, job_type, started_at, heartbeat_at
        FROM ingestion_jobs
        WHERE status = 'running'
          AND (heartbeat_at < NOW() - INTERVAL '30 minutes'
               OR (heartbeat_at IS NULL AND created_at < NOW() - INTERVAL '30 minutes'))
        ORDER BY created_at
        LIMIT 10
    """)).fetchall()

    if stuck:
        subsection(f"Stuck running jobs ({len(stuck)} shown)")
        for jid, jt, started, hb in stuck:
            print(f"  Job {jid}  type={jt}  started={started}  last_heartbeat={hb}")


# ===================================================================
# 12. SOURCE HEALTH
# ===================================================================
def diagnose_sources(db: Session) -> None:
    section("12. CTI SOURCE HEALTH")

    rows = db.execute(text("""
        SELECT
            s.name,
            s.source_type,
            s.is_active,
            s.last_fetched_at,
            COUNT(a.id) AS article_count,
            COUNT(a.id) FILTER (WHERE a.status = 'raw')      AS raw_count,
            COUNT(a.id) FILTER (WHERE a.status = 'rejected')  AS rejected_count,
            COUNT(a.id) FILTER (WHERE a.status = 'embedded')  AS embedded_count
        FROM cti_sources s
        LEFT JOIN cti_articles a ON a.source_id = s.id
        GROUP BY s.id, s.name, s.source_type, s.is_active, s.last_fetched_at
        ORDER BY article_count DESC
    """)).fetchall()

    print(f"\n  {'Source':<30} {'Type':<8} {'Active':>7} {'Last Fetch':<22} {'Total':>6} {'Raw':>6} {'Rej':>6} {'Done':>6}")
    print(f"  {'------':<30} {'----':<8} {'------':>7} {'----------':<22} {'-----':>6} {'---':>6} {'---':>6} {'----':>6}")
    for name, stype, active, last_fetch, total, raw, rej, emb in rows:
        lf = str(last_fetch)[:19] if last_fetch else "never"
        print(f"  {name[:29]:<30} {stype:<8} {str(active):>7} {lf:<22} {total:>6} {raw:>6} {rej:>6} {emb:>6}")


# ===================================================================
# 13. PIPELINE THROUGHPUT (last 24h)
# ===================================================================
def diagnose_throughput(db: Session) -> None:
    section("13. PIPELINE THROUGHPUT (last 24 hours)")

    rows = db.execute(text("""
        SELECT
            event_kind,
            stage,
            COUNT(*) AS cnt
        FROM ingestion_job_events
        WHERE created_at > NOW() - INTERVAL '24 hours'
        GROUP BY event_kind, stage
        ORDER BY stage, cnt DESC
    """)).fetchall()

    if not rows:
        print("\n  No pipeline events in last 24 hours.")
        return

    print(f"\n  {'Stage':<12} {'Event':<30} {'Count (24h)':>12}")
    print(f"  {'-----':<12} {'-----':<30} {'-----------':>12}")
    for event, stage, cnt in rows:
        print(f"  {stage:<12} {event:<30} {cnt:>12}")


# ===================================================================
# 14. LANGUAGE REJECTION ANALYSIS
# ===================================================================
def diagnose_language(db: Session) -> None:
    section("14. LANGUAGE ANALYSIS")

    rows = db.execute(text("""
        SELECT
            COALESCE(language, 'null/not_detected') AS lang,
            COUNT(*) AS cnt,
            COUNT(*) FILTER (WHERE status = 'rejected') AS rejected
        FROM cti_articles
        GROUP BY language
        ORDER BY cnt DESC
        LIMIT 15
    """)).fetchall()

    print(f"\n  {'Language':<20} {'Total':>8} {'Rejected':>10}")
    print(f"  {'--------':<20} {'-----':>8} {'--------':>10}")
    for lang, cnt, rej in rows:
        print(f"  {lang:<20} {cnt:>8} {rej:>10}")


# ===================================================================
# 15. REDIS QUEUE DEPTH (Dramatiq)
# ===================================================================
def diagnose_redis_queues(db: Session) -> None:
    section("15. REDIS QUEUE DEPTH (Dramatiq)")

    try:
        import redis
        r = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
        )
        r.ping()

        queues = ["ingestion", "processing", "enrichment", "embedding", "default", "heartbeat"]
        print(f"\n  {'Queue':<25} {'Pending':>10} {'Delayed':>10}")
        print(f"  {'-----':<25} {'-------':>10} {'-------':>10}")

        for q in queues:
            pending = r.llen(f"dramatiq:{q}")
            delayed = r.zcard(f"dramatiq:{q}.DQ")
            marker = " <<<" if pending > 50 else ""
            print(f"  {q:<25} {pending:>10} {delayed:>10}{marker}")

        # Check for messages in delay queue
        total_delayed = sum(r.zcard(f"dramatiq:{q}.DQ") for q in queues)
        if total_delayed > 0:
            print(f"\n  !!! {total_delayed} messages in delay queues (retrying after backoff)")

    except Exception as exc:
        print(f"\n  Could not connect to Redis: {exc}")
        print("  Skipping queue depth analysis.")


# ===================================================================
# 16. WORD COUNT vs EXTRACTION METHOD (cleaning effectiveness)
# ===================================================================
def diagnose_cleaning_effectiveness(db: Session) -> None:
    section("16. CLEANING EFFECTIVENESS — Word Count by Status")

    rows = db.execute(text("""
        SELECT
            status,
            COUNT(*) AS cnt,
            AVG(word_count) AS avg_words,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY word_count) AS median_words,
            COUNT(*) FILTER (WHERE word_count IS NULL) AS no_word_count,
            COUNT(*) FILTER (WHERE cleaned_content IS NULL OR cleaned_content = '') AS no_cleaned
        FROM cti_articles
        GROUP BY status
        ORDER BY
            CASE status
                WHEN 'raw' THEN 1 WHEN 'cleaned' THEN 2
                WHEN 'extracted' THEN 3 WHEN 'enriched' THEN 4
                WHEN 'embedded' THEN 5 WHEN 'rejected' THEN 6
                WHEN 'failed' THEN 7 ELSE 8
            END
    """)).fetchall()

    print(f"\n  {'Status':<14} {'Count':>7} {'Avg Words':>11} {'Med Words':>11} {'No WC':>7} {'No Clean':>10}")
    print(f"  {'------':<14} {'-----':>7} {'---------':>11} {'---------':>11} {'-----':>7} {'--------':>10}")
    for st, cnt, avg_w, med_w, no_wc, no_clean in rows:
        avg_str = f"{avg_w:.0f}" if avg_w else "N/A"
        med_str = f"{med_w:.0f}" if med_w else "N/A"
        print(f"  {st:<14} {cnt:>7} {avg_str:>11} {med_str:>11} {no_wc:>7} {no_clean:>10}")


# ===================================================================
# 17. BOT BLOCK / CLOUDFLARE DETECTION
# ===================================================================
def diagnose_bot_blocks(db: Session) -> None:
    section("17. BOT/CLOUDFLARE BLOCK ANALYSIS")

    rows = db.execute(text("""
        SELECT
            rejection_reason,
            http_status,
            COUNT(*) AS cnt
        FROM cti_raw_artifacts
        WHERE rejection_reason IN (
            'anti_bot_or_login_page',
            'bot_block_detected',
            'rate_limited',
            'timeout'
        )
        GROUP BY rejection_reason, http_status
        ORDER BY cnt DESC
    """)).fetchall()

    if not rows:
        print("\n  No bot blocks or rate limits detected.")
        return

    total_blocked = sum(r[2] for r in rows)
    print(f"\n  Total blocked fetches: {total_blocked}\n")
    print(f"  {'Reason':<30} {'HTTP Status':>12} {'Count':>8}")
    print(f"  {'------':<30} {'-----------':>12} {'-----':>8}")
    for reason, http_st, cnt in rows:
        print(f"  {reason:<30} {str(http_st or 'N/A'):>12} {cnt:>8}")

    if total_blocked > 10:
        print(f"\n  !!! {total_blocked} fetches blocked — cloudscraper integration should help here")


# ===================================================================
# MAIN — Run all diagnostics
# ===================================================================
def main() -> None:
    print(DIVIDER)
    print("  CTI PIPELINE DIAGNOSTIC REPORT")
    print(f"  Generated: {NOW.isoformat()}")
    print(f"  Database:  {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")
    print(DIVIDER)

    with Session(engine) as db:
        diagnose_article_statuses(db)
        diagnose_stuck_articles(db)
        diagnose_raw_to_cleaned(db)
        diagnose_rejections(db)
        diagnose_degradations(db)
        diagnose_quality_scores(db)
        diagnose_extraction_methods(db)
        diagnose_content_kinds(db)
        diagnose_raw_artifacts(db)
        diagnose_dead_letters(db)
        diagnose_ingestion_jobs(db)
        diagnose_sources(db)
        diagnose_throughput(db)
        diagnose_language(db)
        diagnose_redis_queues(db)
        diagnose_cleaning_effectiveness(db)
        diagnose_bot_blocks(db)

    # ===============================================================
    # STRATEGY OUTPUT
    # ===============================================================
    section("DIAGNOSIS COMPLETE — SEE STRATEGY BELOW")
    print("""
  Run this script and share the output.  The numbers above will reveal
  EXACTLY which of the root causes listed below is hitting you.

  To run:
      cd backend
      python scripts/diagnose_pipeline.py
    """)


if __name__ == "__main__":
    main()
