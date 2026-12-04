# Backend Architecture

## Style

Vertical Slice + DDD leger.

- Each slice owns API, schemas, ORM models, repository contracts, service contracts, and workers.
- No business logic implementation in this phase, only architecture and data schema.
- Cross-cutting concerns stay in core only.

## Hard Rules

- No Celery.
- Dramatiq + Redis for all background jobs.
- APScheduler only triggers workflows that enqueue Dramatiq actors.

## Project Structure

```text
backend/
  app/
    main.py
    healthcheck.py
    core/
      config.py
      common/
      db/
        base.py
        enums.py
        naming.py
        session.py
      infrastructure/
        ai/
        cache/
        queue/
        scheduler/
        vector/
    slices/
      auth/
      architecture/
      chatbot/
      cti/
      ioc/
      scoring/
      remediation/
      tickets/
  alembic/
    env.py
    script.py.mako
    versions/
  db/
    TABLES_BY_FEATURE.md
```

## Slice Ownership

- auth: users, refresh_tokens
- architecture: architecture_documents, architecture_profiles, architecture_zones, architecture_assets, architecture_services, architecture_chunks
- chatbot: chat_sessions, chat_messages
- cti: cti_sources, cti_articles, threat_entities, cti_article_tags, cti_article_attack_techniques, cves, article_cves, ingestion_jobs
- ioc: iocs
- scoring: threat_scores, architecture_matches
- remediation: remediations, llm_generations
- tickets: tickets, integration_configs, audit_logs

See db/TABLES_BY_FEATURE.md for the per-feature table inventory.

## Alembic Strategy

- SQLAlchemy metadata source: app/core/db/base.py (imports all slice models).
- Migration generation method: alembic revision --autogenerate -m "...".
- Apply latest migration: alembic upgrade head.
- Do not keep hand-written initial mega migration in versions when using autogenerate flow.
