"""Investigate CTI pipeline status from PostgreSQL."""
import asyncio
import json
from app.core.db.session import AsyncSessionLocal
from sqlalchemy import text


async def investigate():
    async with AsyncSessionLocal() as db:
        # 1. SecurityWeek source
        r = await db.execute(text("""
            SELECT id, name, url, source_type, is_active, last_fetched_at, created_at
            FROM cti_sources WHERE url LIKE '%securityweek%'
        """))
        sources = r.fetchall()
        print("=== SECURITYWEEK SOURCE ===")
        for s in sources:
            print(dict(s._mapping))
        if not sources:
            r_all = await db.execute(text("SELECT id, name, url FROM cti_sources ORDER BY name"))
            for s in r_all.fetchall():
                print(f"  {dict(s._mapping)}")
            return
        source_id = sources[0].id

        # 2. Recent jobs
        r2 = await db.execute(text("""
            SELECT id, source_id, job_type, status, started_at, completed_at,
                   articles_fetched, articles_processed, articles_failed,
                   error_message
            FROM ingestion_jobs
            WHERE source_id = :sid
            ORDER BY started_at DESC NULLS LAST
            LIMIT 5
        """), {"sid": source_id})
        jobs = r2.fetchall()
        print("\n=== RECENT JOBS ===")
        for j in jobs:
            print(dict(j._mapping))

        if jobs:
            job_id = jobs[0].id
            # 3. Events for latest job
            r3 = await db.execute(text("""
                SELECT id, event_kind, article_id, artifact_id, stage, decision, reason,
                       metadata_json, created_at
                FROM ingestion_job_events
                WHERE job_id = :jid
                ORDER BY created_at DESC
                LIMIT 50
            """), {"jid": job_id})
            events = r3.fetchall()
            print(f"\n=== EVENTS FOR LATEST JOB {job_id} ({len(events)} events) ===")
            for e in events:
                m = dict(e._mapping)
                print(m)

        # 4. Recent articles  
        print("\n=== RECENT ARTICLES (top 15) ===")
        r4 = await db.execute(text("""
            SELECT id, title, status, canonical_url,
                   word_count, quality_composite_score, 
                   usability_decision, language,
                   cleaned_content IS NOT NULL as has_cleaned,
                   content_hash, extraction_method,
                   cleaner_provenance,
                   rejection_reason, clean_error, embed_error,
                   created_at, updated_at
            FROM cti_articles
            WHERE source_id = :sid
            ORDER BY created_at DESC
            LIMIT 15
        """), {"sid": source_id})
        articles = r4.fetchall()
        for a in articles:
            m = dict(a._mapping)
            if m.get("cleaner_provenance") and isinstance(m["cleaner_provenance"], str):
                try:
                    m["cleaner_provenance"] = json.loads(m["cleaner_provenance"])
                except Exception:
                    pass
            print(m)

        # 5. Article status distribution
        print("\n=== ARTICLE STATUS DISTRIBUTION ===")
        r5 = await db.execute(text("""
            SELECT status, COUNT(*) as cnt
            FROM cti_articles WHERE source_id = :sid
            GROUP BY status ORDER BY cnt DESC
        """), {"sid": source_id})
        for row in r5.fetchall():
            print(f"  {row[0]}: {row[1]}")

        # 6. Problematic articles
        print("\n=== PROBLEMATIC ARTICLES (rejected/failed/raw/cleaned) ===")
        r6 = await db.execute(text("""
            SELECT id, title, status, usability_decision,
                   quality_composite_score, word_count,
                   rejection_reason, clean_error
            FROM cti_articles
            WHERE source_id = :sid AND status IN ('rejected', 'failed', 'raw', 'cleaned')
            ORDER BY created_at DESC LIMIT 10
        """), {"sid": source_id})
        for row in r6.fetchall():
            print(dict(row._mapping))

        # 7. Raw artifacts  
        print("\n=== RAW ARTIFACTS (latest 15) ===")
        r7 = await db.execute(text("""
            SELECT id, source_item_id, title, canonical_url,
                   rejection_reason, fetch_status, http_status,
                   dispatch_to_stage2, error_message, created_at
            FROM cti_raw_artifacts
            WHERE source_id = :sid
            ORDER BY created_at DESC LIMIT 15
        """), {"sid": source_id})
        for a in r7.fetchall():
            print(dict(a._mapping))

        # 8. Stuck articles
        print("\n=== STUCK ARTICLES (cleaned but not extracted) ===")
        r8 = await db.execute(text("""
            SELECT id, title, status, created_at, updated_at
            FROM cti_articles
            WHERE source_id = :sid AND status = 'cleaned'
            ORDER BY created_at DESC
        """), {"sid": source_id})
        for row in r8.fetchall():
            print(dict(row._mapping))

        # 9. IOCs from this source's articles
        print("\n=== IOC COUNT PER ARTICLE ===")
        r9 = await db.execute(text("""
            SELECT a.id, a.title, a.status, COUNT(i.id) as ioc_count
            FROM cti_articles a
            LEFT JOIN iocs i ON i.article_id = a.id
            WHERE a.source_id = :sid
            GROUP BY a.id, a.title, a.status
            ORDER BY a.created_at DESC LIMIT 10
        """), {"sid": source_id})
        for row in r9.fetchall():
            print(dict(row._mapping))

        # 10. Threat entities
        print("\n=== ENTITY COUNT PER ARTICLE ===")
        r10 = await db.execute(text("""
            SELECT a.id, a.title, COUNT(te.id) as entity_count
            FROM cti_articles a
            LEFT JOIN threat_entities te ON te.article_id = a.id
            WHERE a.source_id = :sid
            GROUP BY a.id, a.title
            ORDER BY a.created_at DESC LIMIT 10
        """), {"sid": source_id})
        for row in r10.fetchall():
            print(dict(row._mapping))


asyncio.run(investigate())
