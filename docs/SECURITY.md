# Security

In place: per-user data checks, row-level security with no public access, invite list, daily limits,
login throttling, one call per user, request size limits, browser security headers, hidden API docs.

Before inviting anyone:
- Revoke any token or key that was ever pasted into a chat or committed.
- Turn on two-factor login for GitHub, Supabase, Render and Google.
- Keep Supabase email confirmation on. The invite list relies on it.
- Keep the repo private and `.env` out of it.

Before a public launch:
- Independent security review.
- Shared rate limiting if more than one server runs.
- Privacy policy, data retention rules and an incident plan.
- Paid model tier, so chats are not used to improve the provider's products.
