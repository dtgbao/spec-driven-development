from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"

COMMANDS = [
    "docker compose up -d",
    "alembic upgrade head",
    "python -m app.seed",
    "uvicorn app.main:app",
    "npm run dev",
    "pytest",
    "npx vitest run",
]


def test_tc57_readme_lists_commands_in_order():
    text = README.read_text()
    position = -1
    for command in COMMANDS:
        found = text.find(command, position + 1)
        assert found > position, f"{command!r} is missing or out of order"
        position = found
