# Manual authorization acceptance test
1. Login as admin and create readers alice and bob.
2. Upload two different PDFs as admin, note document IDs.
3. Grant alice access to document A only, bob to document B only.
4. Login as alice; GET /documents must list A, not B.
5. Search for a distinctive phrase from B; /search and /ask must not expose B text or metadata.
6. Login as bob; verify the reverse.
7. Revoke alice access to A; next request must show no A content.
8. Try upload and grant with a reader token; both must return 403.
9. Repeat with an expired/invalid token; request must be rejected.
10. Test no permissions at all; empty search must not leak document existence.

This is a manual acceptance checklist, not an automated integration test.
