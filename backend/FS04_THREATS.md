# FS04 threat list

Review these threats against the implementation and replace the status/evidence fields with what you verified. This checklist is for the local training project, not a production security certification.

| Threat | Mitigation to verify | Evidence/status |
|---|---|---|
| Insecure direct object reference: an employee changes a ticket ID to access another employee's ticket or comments. | Ticket ownership is checked server-side on list, detail, create, replace, patch, delete, and comment routes; an agent can access all. | [Add test names and actual result.] |
| Password database exposure. | Store salted adaptive password hashes only; never return a password or password hash in API responses. | [Add hash/response test result.] |
| JWT signing secret exposure or weak signing key. | Read a random secret from `JWT_SECRET_KEY`; keep it out of source control and screenshots; reject missing/short secrets. | [Add configuration review result.] |
| Password guessing or credential stuffing. | [Training limitation: login rate limiting/account lockout is not implemented. For production, add a tested rate limit and monitoring.] | [Record limitation or verified control.] |
| Malformed input or accidental detail leakage. | Pydantic validates request fields; generic API errors avoid stack traces. Review ORM parameter binding and error output. | [Add validation/error tests and result.] |

## Scope note

This project uses SQLite and bearer tokens for a local lab. It does not include email verification, password reset, refresh-token rotation, logout/revocation, login throttling, or a production secret store. Do not use real people, passwords, tickets, or credentials in this project.
