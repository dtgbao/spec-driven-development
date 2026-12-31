# Template of the security report

Use this format for each issue:

```markdown
### Security Report

**[ID, e.g., S1: Issue title]**
- **Issue**: [Vulnerability class and CWE ID if known, e.g., SQL injection (CWE-89)]
- **Location**: [file:line, function, or component]
- **Severity**: [Critical | High | Medium | Low | Informational]
- **Status**: [Identified | Remediated | Prevented | Mitigated]
- **Proof**: [The test, the command or the run of the app that shows the issue, and what it showed; or "None", with what was tried]
- **Action**: [What was changed, or what insecure approach was avoided and why; if no changes were made, state that and recommend remediation]
- **Recommended fix**: [For an **Identified** issue with a proof: the smallest diff, with a line `// <path>:<start>-<end>` above each hunk; state whether it was tested]
- **Residual risk**: [Anything the user must still do, such as rotating an exposed secret or configuring a server setting, or "None"]
```

- Order issues by severity, highest first.
- Use **Identified** when a vulnerability was found and remains unresolved, including during a read-only review. State "No changes made" in the action and describe the recommended remediation and remaining risk.
- Use **Prevented** when the insecure pattern was never written (e.g., parameterized the query instead of concatenating), **Remediated** when existing vulnerable code was fixed, and **Mitigated** when risk was reduced but not eliminated.
- For an **Identified** issue, give the input and what the person gets in **Issue**, and the path through the code in **Location**. A broken rule with no proof is **Informational**, and it gets no recommended fix.
- Name the reference(s) that applied, e.g., "Guided by: input-validation-injection".
- If no security issues apply, write "Security Report: No security issues identified." and list which security boundaries were considered.
- After the last issue, list what was checked, what was checked and safe, and what was not checked.
- If the response itself must be machine-readable or exact (e.g., it is parsed as JSON or used verbatim as code), do not add the report to it; put the report where the host allows (such as a PR description or separate note) or omit it.
- Never include secret values; include the type of secret and the location, with only the prefix.
