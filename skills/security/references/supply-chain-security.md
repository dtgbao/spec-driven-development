# Dependency & Supply Chain Security

Read this for: adding or updating dependencies; pinning, package hygiene, SBOM, provenance, artifact signing, integrity, private registries, vulnerability management, or compromised-package response.
See also: `devops-ci-cd-containers`.

Control third-party risk across ecosystems, from selection and pinning to provenance, scanning, and rapid response.

## Policy and Governance

- Maintain allow-listed registries and scopes; disallow direct installs from untrusted sources.
- Require lockfiles and version pinning; prefer digest pinning for images and vendored assets.
- Generate SBOMs for apps/images; store with artifacts; attest provenance (SLSA, Sigstore).

## Package Hygiene (npm focus applicable to others)

- Regularly audit (`npm audit`, ecosystem SCA) and patch; enforce SLAs by severity.
- **Use deterministic builds**: lockfile-enforcing installs (e.g., `npm ci`, not `npm install`) in CI/CD; maintain lockfile consistency.
- Avoid install scripts that execute on install when possible; review for risk.
- Scope private registries explicitly (e.g., `.npmrc`); avoid wildcard registries; enable integrity verification.
- Enable account 2FA for publishing; prefer trusted publishing (OIDC) from CI over long-lived publish tokens.

## Development Practices

- Minimize dependency footprint; remove unused packages; prefer stdlib/first-party for trivial tasks.
- **Protect against typosquatting and protestware**: pin maintainers, monitor releases, and use provenance checks.
- Before adding a dependency, verify it is the intended, maintained package in your approved registry; AI-suggested package names are sometimes hallucinated and then registered by attackers.
- **Hermetic builds**: no network in compile/packaging stages unless required; cache with authenticity checks.
- Automate dependency updates, with tests and a review before the merge.

## CI/CD Integration

- SCA, SAST, IaC scans in gates; fail on criticals; require approvals for overrides with compensating controls.
- Sign artifacts; verify signatures at deploy; enforce policy in admission.

## Vulnerability Management

- **For patched vulnerabilities**: test and deploy updates; document any API breaking changes.
- **For unpatched vulnerabilities**: implement compensating controls (input validation, wrappers) based on CVE type; prefer direct dependency fixes over transitive workarounds.
- Document risk decisions; escalate acceptance to appropriate authority with business justification.
- Remediate a high-severity vulnerability within its SLA, or mitigate and document it.

## Incident Response

- Maintain rapid rollback; isolate compromised packages; throttle rollouts; notify stakeholders.
- Monitor threat intel feeds (e.g., npm advisories); auto-open tickets for critical CVEs.

## Verify

- Change a version in the manifest and not in the lockfile. The build stops.
- Deploy an artifact with no signature. The deployment refuses it.
- Install with no network after the download step. The build passes.
