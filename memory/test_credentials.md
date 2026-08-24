# Test Credentials — ApexQuant Elite

Auth: Emergent-managed Google OAuth (tidak ada password yang dikelola aplikasi).

## Seeded QA session (MongoDB db: apexquant_db)
- user_id: `test-user-apex`
- email: `qa.apex@example.com`
- name: QA Trader
- session_token: `test_session_apex_001` (berlaku 7 hari sejak 2026-08-24)

Cara pakai:
- API: header `Authorization: Bearer test_session_apex_001`
- Browser: cookie `session_token=test_session_apex_001` (httpOnly, secure, sameSite=None) pada domain preview

Re-seed bila kedaluwarsa: lihat `/app/auth_testing.md`.

## Roles
Belum ada RBAC — semua user memiliki akses sama, data terisolasi per `user_id`.
