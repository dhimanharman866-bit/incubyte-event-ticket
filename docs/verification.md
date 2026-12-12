# Verification · 12 December 2026

[pytest JUnit output](results.xml) records each test and its runtime. The local hostname is redacted.

| Check | Result |
| --- | --- |
| PostgreSQL 17 and Alembic | Test and demo databases migrated to 003 |
| Registration | Four original behaviors plus validation response privacy |
| Login | Token issuance, invalid password, persisted admin role |
| Discovery | Bearer checks, upcoming events, partial name, venue, category, both date and price bounds |
| Administration | Customer denied all writes, create, edit, add seats, delete and duplicate event codes |
| Booking | Invalid counts and past events leave inventory and records unchanged. A price edit preserves the booking total. |
| Concurrent booking | Two simultaneous requests for one seat returned one 201 and one 409. One record remained and zero seats were available. |
| Personal history | Only the buyer sees their booking |
| Cancellation | Another user and a late cancellation leave seats and status unchanged. A second cancellation cannot restore tickets again. |
| API suite | 23 passed, 0 failed, 0 skipped. One AnyIO plugin deprecation warning under pytest 9. |
| Vite | Production build passed |
| Microsoft Edge via Playwright | Customer signup, sold-out state, category filter, quantity selection, booking, mobile cancellation and login passed. Admin login, creation, editing, adding seats and deletion passed. |

## Reproduction

Run the [setup and verification commands](../README.md) against separate PostgreSQL databases. The browser script uses the built frontend served by Vite preview, with requests proxied to a running FastAPI server. Desktop and mobile screenshots use 1440 and 390 CSS pixels respectively.

## Test-first evidence

The original registration suite failed on 404. Login, discovery, booking, history and cancellation also failed on absent routes. Admin writes initially returned 405 because the listing existed. The credential validation regression failed on an echoed input value. The local Git history contains a red, green and refactor commit for each feature group. The tests use FastAPI TestClient and actual database connections. No external service mocks are used.
