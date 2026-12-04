# Tables By Feature (Vertical Slice + DDD Leger)

This file documents table ownership by feature slice.
The source of truth for Alembic autogenerate is SQLAlchemy models in app/slices/\*/models.py.

## auth

- users
- refresh_tokens

## architecture

- architecture_documents
- architecture_profiles
- architecture_zones
- architecture_assets
- architecture_services
- architecture_chunks

## chatbot

- chat_sessions
- chat_messages

## cti

- cti_sources
- cti_articles
- threat_entities
- cti_article_tags
- cti_article_attack_techniques
- cves
- article_cves
- ingestion_jobs

## ioc

- iocs

## scoring

- threat_scores
- architecture_matches

## remediation

- remediations
- llm_generations

## tickets

- tickets
- integration_configs
- audit_logs
