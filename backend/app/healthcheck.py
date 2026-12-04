import argparse
import os
import sys
from functools import lru_cache
from pathlib import Path

import psycopg
import redis
import requests


@lru_cache(maxsize=1)
def _settings_values() -> dict[str, str]:
    try:
        from .core.config import settings
    except Exception:
        return {}

    return {
        "REDIS_HOST": settings.redis_host,
        "REDIS_PORT": str(settings.redis_port),
        "REDIS_DB": str(settings.redis_db),
        "POSTGRES_HOST": settings.postgres_host,
        "POSTGRES_PORT": str(settings.postgres_port),
        "POSTGRES_DB": settings.postgres_db,
        "POSTGRES_USER": settings.postgres_user,
        "POSTGRES_PASSWORD": settings.postgres_password,
        "QDRANT_URL": settings.qdrant_url,
    }


@lru_cache(maxsize=1)
def _env_file_values() -> dict[str, str]:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return {}

    values: dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()

        if not key:
            continue

        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]

        values[key] = value

    return values


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is not None:
        return value

    env_file_value = _env_file_values().get(name)
    if env_file_value is not None:
        return env_file_value

    return _settings_values().get(name, default)


def check_redis() -> None:
    client = redis.Redis(
        host=_env("REDIS_HOST", "redis"),
        port=int(_env("REDIS_PORT", "6379")),
        db=int(_env("REDIS_DB", "0")),
        socket_connect_timeout=3,
    )
    if not client.ping():
        raise RuntimeError("Redis ping returned false.")


def check_postgres() -> None:
    conn_info = (
        "host={host} port={port} dbname={db} user={user} password={password} connect_timeout=3"
    ).format(
        host=_env("POSTGRES_HOST", "postgres"),
        port=_env("POSTGRES_PORT", "5432"),
        db=_env("POSTGRES_DB", "pi2026"),
        user=_env("POSTGRES_USER", "threat_user"),
        password=_env("POSTGRES_PASSWORD", "pi2026"),
    )
    with psycopg.connect(conn_info) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            cur.fetchone()


def check_qdrant() -> None:
    qdrant_url = _env("QDRANT_URL", "http://qdrant:6333").rstrip("/")
    response = requests.get(f"{qdrant_url}/readyz", timeout=3)
    if response.status_code != 200:
        raise RuntimeError(
            f"Qdrant readiness check failed with status {response.status_code}."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Container health check")
    parser.add_argument("role", nargs="?", default="service")
    args = parser.parse_args()

    try:
        check_redis()
        check_postgres()
        check_qdrant()
    except Exception as exc:
        print(f"[{args.role}] healthcheck failed: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
