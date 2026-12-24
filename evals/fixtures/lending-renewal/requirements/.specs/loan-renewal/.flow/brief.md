SPEC loan-renewal WORKFLOW requirements-first PHASE requirements
TOOL python3 @PLUGIN@/skills/spec/scripts/spec.py
TEMPLATE @PLUGIN@/skills/spec/templates/requirements.md
RULES @PLUGIN@/skills/spec/templates/rules.md
LINT python3 @PLUGIN@/skills/spec/scripts/spec_lint.py .specs/loan-renewal
IN .specs/loan-renewal/.flow/intent.md .specs/loan-renewal/.flow/exploration.md
OUT .specs/loan-renewal/requirements.md
TEST PYTHONPATH=src python3 -m unittest discover -s tests
ANSWERS .specs/loan-renewal/.flow/interview.md
REPORT Your last message is the four report lines of your instructions, and no other text.
