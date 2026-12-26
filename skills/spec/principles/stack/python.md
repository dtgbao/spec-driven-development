# Stack: a server in Python

Checked: 2026-12-25

| Need | Options, most used first |
|---|---|
| Routes | **FastAPI** · Flask · Django (an app that is mostly admin pages) |
| Check of input and output | **Pydantic** · marshmallow · msgspec |
| Database | **PostgreSQL** · SQLite (one process on one machine) |
| Access to the database | **SQLAlchemy 2** with an async session · Django ORM (with Django) · SQLModel |
| Change of a table | **Alembic** · Django migrations (with Django) · Aerich (with Tortoise) |
| A slow job after a request | **Celery** · RQ · Taskiq (async jobs) |
| Broker of the jobs | **Redis** · RabbitMQ (strict delivery) · SQS (on AWS) |
| A flow of many steps that survives a crash, waits for days or undoes steps | **Temporal** · Prefect (data work) · Airflow (planned data work) |
| Events that many consumers read, or read again later | **Kafka with confluent-kafka** · Kafka with kafka-python · Kafka with aiokafka |
| Retry of an outside call | **tenacity**, or the retry of the job queue · stamina |
| Dependencies from outside | **`Depends`** of FastAPI · dependency-injector · dishka (jobs and routes share many parts) |
| Tests | **pytest** |
| Lint | **Ruff** · Flake8 · Pylint |
| Format | **Ruff** · Black |
| Types | mypy · **ty** (fast, from the team of Ruff) · Pyright |

## Layouts

- **By layer** (one domain, a small app): `app/api/`, `app/services/`, `app/repositories/`, `app/models/`, `app/core/`, `migrations/`, `tests/`
- By feature (more than about five domains): `app/<feature>/` with its routes, service, repository and models, `app/core/`, `migrations/`, `tests/`
- Package in `src/` (a library or a command): `src/<package>/`, `tests/`
