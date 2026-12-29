# ADR-0001: Keep language knowledge out of the scripts of spec

**Status:** Accepted · **Date:** 2026-12-29

**Context:** The `spec` skill must work for any project in any language. Its scripts had lists of file extensions, test file names, test runner output and tools. Each language that a list did not have was a wrong result.

**Decision:** The scripts of `spec` name no language, framework or tool. The agent finds these facts, and the scripts use its records. A list is never complete, and an agent can read any repository.

**Rejected:**
- **Longer lists:** each new language needs a release, and the next one still fails.
- **A setting for each list:** the user must repair a fault that the agent can prevent.

**Consequences:**
- A repository in any language gets the same workflow.
- The scripts depend on correct records of the agent.
- A script cannot see that a command ran no test if its exit code is 0. The red step still catches this for a new behavior. For other tasks, the agent confirms it.
