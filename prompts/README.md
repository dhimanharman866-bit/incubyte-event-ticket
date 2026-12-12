# OpenAI Codex prompt index

The links below open the original wording in the [available conversation copy](Codex.txt). The descriptions explain the purpose of each request.

| Request | Scope and acceptance criteria | Evidence |
| --- | --- | --- |
| [01 · Assessment review](Codex.txt#L1) | Identify the required endpoints, booking rules, development process and submission materials before changing code. | [API and business rules](../README.md#api-and-business-rules) |
| [02 · Development workflow](Codex.txt#L183) | Use FastAPI and PostgreSQL for API tests. Keep test data independent and verify persisted changes. | [Shared test fixtures](../backend/tests/conftest.py) |
| [03 · Registration tests](Codex.txt#L241) | Write failing tests for regular accounts, duplicate email addresses, privilege escalation and password handling. Distinguish missing behavior from environment failures. | [Registration suite](../backend/tests/test_register.py) |
| [04 · Admin registration restriction](Codex.txt#L333) | Require HTTP 422 when a public request includes `is_admin=true`. Verify that no account is created for that email. | [Registration assertions](../backend/tests/test_register.py) |
| [05 · Implementation and verification](Codex.txt#L396) | Complete authentication, event management, booking and cancellation in separate test-first phases. Verify concurrent purchases, customer and admin workflows, and the production build. | [Test report](../docs/results.xml) and [browser checks](../docs/verification.md) |

## Archive status

The working copy ends during implementation. Later messages, including the UI redesign, are missing. Before submission, include the complete native export or public share link for each assessment session. Preserve the original wording and format. Redact credentials, personal information and local paths as permitted by the brief.
