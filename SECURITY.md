# Security Policy

YechuFraud is a portfolio/research prototype. It is **not** authorized for production banking or automated financial decisions.

## Supported scope

Security fixes and documentation improvements are accepted for repository code, dependency/config handling, data privacy, and API behavior. There is no hosted production service associated with this repository.

## Reporting a vulnerability

Do not include real financial data, customer data, credentials, or secrets in an issue. Open a private security advisory through the repository hosting provider if available, or contact the repository owner. Include:

- affected file or endpoint
- reproduction steps using synthetic or public dataset values
- expected and observed behavior
- potential impact
- suggested mitigation, if known

Do not test against systems you do not own or have permission to assess.

## Security controls implemented

- Strict Pydantic validation for all 30 features.
- Validation errors do not echo submitted feature values.
- Raw transaction features are not persisted; only prediction metadata and derived SHAP contributions are stored.
- Structured logs avoid request bodies and credentials.
- Artifact SHA-256 hashes are verified before deserialization.
- Defensive HTTP response headers and sanitized request IDs.
- Parameterized SQLAlchemy queries.
- Non-root backend container and no-new-privileges Compose settings.
- Environment secrets excluded from Git.
- PostgreSQL has no exposed host port in Compose.
- Frontend production build uses no backend secrets.

## Known gaps

- No authentication or authorization.
- No API rate limiting or edge request-size limits.
- No production TLS configuration in the repository.
- No secrets manager integration.
- No dependency-vulnerability scanning is enforced beyond CI/installation tooling.
- Joblib artifacts are integrity-checked but must originate from a trusted training process.
- CORS is configurable but not a substitute for authentication.
- No penetration testing, load testing, or external security audit has been performed.
- No data retention/deletion workflow is implemented.

Use synthetic or public dataset inputs when exercising the API. Never submit real cardholder data to a local demonstration instance.