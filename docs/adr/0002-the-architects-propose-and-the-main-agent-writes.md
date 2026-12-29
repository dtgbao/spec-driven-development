# ADR-0002: The architects of an arena propose, and the main agent writes

**Status:** Accepted · **Date:** 2026-12-29

**Context:** The shape of a system is expensive to change later, so the user wants to compare 2 or 3 independent designs. In version 0.11, a subagent wrote the documents. It did not hear the user, so each open decision cost a restart.

**Decision:** An arena is a mode of `spec-system` that runs only when the user asks for it. Each `spec-architect` writes a full proposal with its own research. The main agent merges the best parts, the user selects, and the main agent writes the document.

**Rejected:**
- **One architect for each system design:** it keeps the main context small. But it adds cost to each design, and it gives nothing to compare.
- **An arena for the approach of one spec:** the approach question already compares the options. `spec-analyst` goes deeper on request.
- **One shared research run:** before a shape exists, it must guess the parts. After that, it comes too late to change the shape.
- **A judge of another vendor:** most harnesses cannot start one. The user is the last judge.

**Consequences:**
- The normal mode does not change. There, the main agent still reads the code and the price pages itself.
- Each architect repeats the price research, so 3 architects cost more than 2.
- All architects use the same model. Only their priorities make the proposals different.
- No run has measured if an arena gives a better design.
