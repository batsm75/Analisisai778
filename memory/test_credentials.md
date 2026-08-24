# Test Credentials — ApexQuant Elite

**Tidak ada sistem login.** Aplikasi memakai identitas anonim per-browser.
Saat website dibuka pertama kali, backend otomatis membuat user anonim dan menyimpan
token di cookie httpOnly (`session_token`, 1 tahun) + localStorage.

## Cara mendapatkan sesi untuk pengujian API
```
curl -X POST $BASE/api/auth/device -H "Content-Type: application/json" -d '{}'
# -> {"user": {...}, "session_token": "dev_..."}
# lalu pakai: -H "Authorization: Bearer dev_..."
```

## LocalStorage keys (frontend)
- `apexquant_device_id` — identitas stabil per browser
- `apexquant_session_token` — token sesi (fallback Bearer bila cookie diblokir)

## Legacy
Token lama `test_session_apex_001` (user_id `test-user-apex`) masih valid untuk pengujian API.

## Roles
Belum ada RBAC. Data terisolasi per `user_id` (per browser).
