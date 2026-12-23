# Plutus research workspace

## Decision 1 · Keep a single Django service

The reference on 23 December 2026 was main ba1290a. The December hardening branch 5371e2c is five commits ahead with no divergence. It adds quota enforcement, PostgreSQL configuration and a count-first recovery tool. Nine baseline tests passed with Python 3.12 and Django 6.0.6 on an isolated database. We used this descendant and left the separate November Next.js and FastAPI experiment alone. Its Vercel projects target other frameworks and their latest previews failed. They are not verified deployment targets for Django.

The old home is chat-only. It guesses listings by substring, presents a previous close as live and swaps currency labels. Settings includes inert controls. Password-backed sessions, account IDs, the original migration chain through assistant 0004, provider failure codes and conditional chat limits should survive. Keep the existing URL paths. Use self-hosted static assets and session-authenticated JSON. Keep calculations in Python and outside of text generation. Store snapshots and evaluations before serving them. Use a scheduler invoking management commands rather than a second paid runtime until the workload needs a queue.

## Implementation checklist

- [x] Verify first-party source by Git blob IDs. Exclude the virtual environment, bytecode and SQLite files. Keep work on an isolated branch.
- [ ] Validate instrument, history and source snapshots, research, comparisons and watchlists.
- [ ] Reconcile portfolios, consent, capacity, scenarios and alerts.
- [ ] Evaluate return intervals offline and ground copilot responses.
- [ ] Exercise fresh installs, permission boundaries, browser flows, performance and rollback.
- [ ] Owner release gates below.

## Private data and release gates

Treat previously published credentials and account data as exposed. No checkout of the tracked database or historical secret file is needed. Remove these paths from the new snapshot without rewriting history. The default branch and prior commits remain public until owners coordinate remediation. Restrict access, revoke exposed provider keys, review billing and access logs, invalidate sessions, require password resets and have incident responders determine notification and retention duties. Coordinate sensitive history cleanup with owners of clones and forks. Never reuse the public database. See API_SETUP.md.

Do not point this branch at an existing database until a private backup, staging restore, row and primary key reconciliation, login check and written cutover and rollback approval are complete. Confirm the intended private PostgreSQL project with the account owner. No project with the supplied name was visible in this session. Managed service credentials belong only in the target environment. Keep any unverified market feed, personalized advice, broker integration, live orders and paid infrastructure disabled.
