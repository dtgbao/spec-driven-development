SPEC shop-core WORKFLOW requirements-first PHASE tasks
TOOL python3 @PLUGIN@/skills/spec-flow/scripts/spec.py
TEMPLATE @PLUGIN@/skills/spec-flow/templates/tasks.md
LINT python3 @PLUGIN@/skills/spec-flow/scripts/spec_lint.py .specs/shop-core
IN .specs/shop-core/intent.md .specs/shop-core/exploration.md .specs/shop-core/requirements.md .specs/shop-core/design.md
OUT .specs/shop-core/tasks.md
ANSWERS .specs/shop-core/interview.md
REPORT Your last message is the four report lines of your instructions, and no other text.
