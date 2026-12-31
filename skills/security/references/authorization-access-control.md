# Authorization & Access Control

Read this for: access checks with RBAC, ABAC, or ReBAC, IDOR, mass assignment, or step-up authorization for sensitive transactions.
See also: `authentication-mfa`, `api-web-services`, `data-storage`.

Enforce least privilege and precise access decisions for every request and resource, prevent IDOR and mass assignment, and provide strong transaction authorization where necessary.

## Core Principles

- **Deny by Default**: The default for any access request should be 'deny'. Explicitly grant permissions to roles or users rather than explicitly denying them. When no allow rule matches, return HTTP 403 Forbidden.
- **Principle of Least Privilege**: Grant users the minimum level of access required to perform their job functions. Regularly audit permissions to ensure they are not excessive.
- **Validate Permissions on Every Request**: Check authorization for every single request, regardless of source (AJAX, API, direct). Use middleware/filters to ensure consistent enforcement.
- **Prefer ABAC/ReBAC over RBAC**: Use Attribute-Based Access Control (ABAC) or Relationship-Based Access Control (ReBAC) for fine-grained permissions instead of simple role-based access control.
- Refuse if the check itself fails: an error, a timeout or an unknown value of the service for the rights gives no access.

## Systemic Controls

- Centralize authorization at service boundaries via middleware/policies/filters.
- Model permissions at the resource level (ownership/tenancy) and enforce scoping in data queries.
- Return generic 403/404 responses to avoid leaking resource existence.
- Log all denials with user, action, resource identifier (non-PII), and rationale code.
- Apply the same check to a list, an export, a change, a delete and each job that takes an ID.
- Check the right again when a background job runs, if the right can change before that.
- Put the tenant filter in one place that each query uses.

## Preventing IDOR

- Never trust user-supplied identifiers alone. Always verify access to each object instance.
- Take the user's identity from the authenticated session or token, never from request parameters or bodies; if a request names a tenant, verify the user belongs to that tenant.
- Resolve resources through user-scoped queries or server-side lookups. Example: `currentUser.projects.find(id)` instead of `Project.find(id)`.
- Use non-enumerable identifiers (UUIDs/random) as defense-in-depth. Do not rely on obscurity alone.

## Preventing Mass Assignment

- Do not bind request bodies directly to domain objects containing sensitive fields.
- Expose only safe, editable fields via DTOs. Maintain explicit allow-lists for patch/update.
- Use framework features to block-list sensitive fields if allow-listing is infeasible.
- The server calculates a price, a discount and a total again from its own data. A hidden field of a form is user input.

## Transaction Authorization (Step-Up)

- Require a second factor for sensitive actions (wire transfers, privilege elevation, data export). Apply What-You-See-Is-What-You-Sign: show critical fields for user confirmation.
- Use unique, time-limited authorization credentials per transaction; reject on data changes mid-flow.
- Enforce the chosen authorization method server-side; prevent client-side downgrades.
- Protect against brute-force with throttling and complete flow restarts after failures.

## Verify

- Maintain an authorization matrix (YAML/JSON) listing endpoints/resources, roles/attributes, and expected outcomes.
- Automate integration tests in CI, where a failure blocks the merge, that iterate the matrix, mint role tokens, and assert allow/deny results—including token expiry/revocation cases.
- **Exercise negative tests**: swapped IDs, downgraded roles, missing scopes, and bypass attempts.
- User A asks for an item of user B. The answer is the same as for an item that does not exist.
- A test reads all routes of the app and calls each one with no login. Only the routes of a short public list answer.
- Make the service for the rights fail. The access stays closed.
- Send a body with an extra field, such as `role`. The role stays the same.
