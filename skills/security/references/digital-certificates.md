# Digital Certificates

Read this for: X.509 certificates embedded in code or loaded from `.pem`, `.crt`, `.cer`, `.der`, or related files.
See also: `crypto-algorithms`, `additional-cryptography`, `hardcoded-credentials`.

Identify X.509 certificates embedded in code or loaded from files, flag them for verification of expiration, key strength, signature algorithm, and issuer, and report every concern with a clear explanation and recommended action.

## Identifying Certificate Data

- **PEM-encoded strings**: multi-line string literals or constants that begin with `-----BEGIN CERTIFICATE-----` and end with `-----END CERTIFICATE-----`.
- **File operations**: reads of files with common certificate extensions such as `.pem`, `.crt`, `.cer`, and `.der`.
- **Library calls**: functions that load or parse certificates, such as OpenSSL's `PEM_read_X509`, Python's `cryptography.x509.load_pem_x509_certificate`, or Java's `CertificateFactory`.

## Inspection

- Flag every identified certificate for verification; each of the checks below must pass before the certificate meets security requirements.
- Recommend inspecting the certificate with `openssl x509 -text -noout -in <certificate_file>`, which shows expiration dates, key algorithm and size, signature algorithm, and issuer/subject information.

## Expiration Status

- Expired (`notAfter` date in the past): CRITICAL VULNERABILITY. Report: `This certificate expired on [YYYY-MM-DD]. It is no longer valid and will be rejected by clients, causing connection failures. It must be renewed and replaced immediately.`
- Not yet valid (`notBefore` date in the future): Warning. Report: `This certificate is not yet valid. Its validity period begins on [YYYY-MM-DD].`

## Public Key Strength

- **Weak keys**: RSA keys with a modulus smaller than 2048 bits; Elliptic Curve (EC) keys using curves with less than a 256-bit prime modulus (e.g., `secp192r1`, `P-192`, `P-224`).
- **Severity**: High-Priority Warning.
- **Report**: `The certificate's public key is cryptographically weak ([Algorithm], [Key Size]). Keys of this strength are vulnerable to factorization or discrete logarithm attacks. The certificate should be re-issued using at least an RSA 2048-bit key or an ECDSA key on a P-256 (or higher) curve.`

## Signature Algorithm

- **Insecure algorithms**: any signature algorithm using MD5 or SHA-1 (e.g., `md5WithRSAEncryption`, `sha1WithRSAEncryption`) on leaf or intermediate certificates. The self-signature on a root trust anchor is not validated, so it need not be flagged.
- **Severity**: High-Priority Warning.
- **Report**: `The certificate is signed with the insecure algorithm '[Algorithm]'. This makes it vulnerable to collision attacks, potentially allowing for certificate forgery. It must be re-issued using a signature based on the SHA-2 family (e.g., sha256WithRSAEncryption).`

## Self-Signed Certificates

- **Condition**: the certificate's `Issuer` and `Subject` fields are identical and its signature verifies with its own public key (identical names alone mean self-issued, e.g., a CA key-rollover certificate, not self-signed).
- **Severity**: Informational.
- **Report**: `This is a self-signed certificate. Ensure this is intentional and only used for development, testing, or internal services where trust is explicitly configured. Self-signed certificates should never be used for public-facing production systems as they will not be trusted by browsers or standard clients.`

## Reporting

- Keep feedback direct and easy to understand.
- Always explain how these checks were applied and why they were applied.
- Every report states the severity, the reason, and the required action.
- For a hardcoded certificate, report the variable and the concern: it cannot be easily rotated, and it can have security issues that are not immediately visible in the code. Action: verify it before deployment, and load certificates from external files or a certificate store for easier rotation.
- For a certificate that is loaded from a file, report the path. Action: verify it before deployment.
- **List the required verification in each report**: expiration, key strength, signature algorithm and self-signed.

## Verify

- Connect to a server with an expired certificate, one with another host name, and one of an unknown issuer. The client refuses each one.
- Replace the certificate with a new one. The app uses it with no change of the code.
