"""Reset rejected SecurityWeek articles so they can be reprocessed by Stage 2."""
import asyncio
from app.core.db.session import AsyncSessionLocal
from sqlalchemy import text

SOURCE_ID = "468ee550-2c1a-4f33-9ee2-e73ab96237ab"


async def reset_articles():
    async with AsyncSessionLocal() as db:
        # Reset rejected articles to 'raw' so Stage 2 re-picks them
        r = await db.execute(text("""
            UPDATE cti_articles
            SET status = 'raw',
                cleaned_content = NULL,
                content_hash = NULL,
                content_kind = NULL,
                usability_decision = NULL,
                quality_composite_score = NULL,
                word_count = NULL,
                paragraph_count = NULL,
                is_probably_truncated = NULL,
                cti_keyword_density = NULL,
                extraction_method = NULL,
                cleaner_provenance = NULL,
                clean_error = NULL,
                rejection_reason = NULL,
                degradation_reasons = NULL,
                updated_at = NOW()
            WHERE source_id = :sid AND status = 'rejected'
            RETURNING id, title
        """), {"sid": SOURCE_ID})
        rows = r.fetchall()
        await db.commit()
        print(f"Reset {len(rows)} articles to 'raw':")
        for row in rows:
            print(f"  {row[1]}")


asyncio.run(reset_articles())
