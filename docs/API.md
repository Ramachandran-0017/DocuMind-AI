# HTTP guide

Open [Swagger](http://localhost:5173/docs) with the single-process launcher, or [Swagger on the development API](http://localhost:8000/docs). The [generated OpenAPI schema](openapi.json) lists method, path parameters and request bodies. The Nginx stack exposes /api only. The following examples use PowerShell 7 and the launcher.

```powershell
$base = 'http://localhost:5173/api/v1'
$email = Read-Host 'Your registered email'
$secret = Read-Host 'Password' -AsSecureString
$body = @{email=$email;password=[Net.NetworkCredential]::new('', $secret).Password} | ConvertTo-Json
$login = Invoke-RestMethod "$base/auth/login" -Method Post -ContentType application/json -Body $body -SessionVariable browser
$headers = @{Authorization="Bearer $($login.access_token)"}
$upload = Invoke-RestMethod "$base/documents/upload" -Method Post -Headers $headers -Form @{file=Get-Item .\docs\samples\invoice.txt}
$doc = "$base/documents/$($upload.id)"
do {
    Start-Sleep 2
    $state = Invoke-RestMethod "$doc/status" -Headers $headers
} while ($state.status -in 'Uploaded','Queued','Processing')
$state | Select-Object name,status,category,pages
if ($state.status -ne 'Completed') {throw $state.error}
$q = @{query='What is the total amount?';documents=@($upload.id)} | ConvertTo-Json
$reply = Invoke-RestMethod "$base/ai/chat" -Method Post -Headers $headers -ContentType application/json -Body $q
$reply.text
$reply.sources | Select-Object number,name,page,excerpt
Invoke-RestMethod "$doc/export/json" -Headers $headers
Invoke-RestMethod "$base/auth/logout" -WebSession $browser -Method Post
Remove-Variable login,headers,body,secret,browser
```

A projected response for this sample is shown below. Actual responses include generated IDs.

```json
{"text":"Total amount: INR 210 [1]","sources":[{"number":1,"name":"invoice.txt","page":1}],"tokens":null}
```

## Route map

All paths below follow `/api/v1`. Protected requests require a bearer access token. Use the same refresh-cookie session for `POST /auth/refresh` and replace the access token in memory. The previous session token stops working. Credentials never belong in URL query parameters.

| Method and path | Contract |
|---|---|
| POST /auth/register | name, email, password of 10–128 characters. Returns 201, public user, bearer token and HttpOnly cookie. |
| POST /auth/login, /auth/logout, /auth/refresh | Email and password for login. Cookie for rotation or logout. |
| POST /auth/forgot-password, /auth/reset-password | Email starts delivery when configured. Reset accepts token and new password. |
| GET, PATCH, DELETE /auth/me | Read user, update name/ocr/summarize or confirm deletion with password. |
| POST /auth/password | current and password. Sign in again after changing. |
| POST /documents/upload | One multipart file per call. Returns 202 with queued metadata. Batch UI sends separate calls. |
| GET /documents | q, category, status, sort, page, size. Sort by recent, oldest, name or size. Size is 1–100. Returns total and items. |
| GET, PATCH, DELETE /documents/{id} | Read details, rename using name, or request deletion. |
| GET /documents/{id}/status, /text, /download | Current metadata, ordered text pages, or original file respectively. |
| POST /documents/{id}/reprocess | Retry a failed document. |
| POST /ai/classify, /ai/summarize, /ai/extract | Supply document_id. Uses pipeline results and generates a summary on demand when absent. |
| PATCH /ai/extract | Send document_id and the full values object. Corrected data replaces prior fields. |
| GET /documents/{id}/export/{kind} | csv or json. CSV is a field/value table with line items encoded as JSON. |
| POST /search/{mode} | keyword, semantic or hybrid. Accepts query, optional documents array, category and limit of 1–30. |
| POST /ai/chat, /ai/chat/stream | Same body, plus optional conversation_id. Empty documents searches all owned completed files. SSE frames carry delta or done. |
| GET, POST /conversations | List 50 at a time via page, or create using title. |
| GET, DELETE /conversations/{id} | Ordered messages and evidence or deletion. |
| GET /analytics/dashboard, /analytics/documents, /analytics/ai-usage, /analytics/ml-models | Live aggregates, operation totals and model evidence. |
| GET /settings, /admin | Configuration status or privileged service statistics and accounts. |
| PATCH /admin/users/{id} | Administrator supplies both active and admin. Permission changes revoke sessions. |
| GET /health, /ready | Process liveness and checks for SQL, classifier, Qdrant and configured Redis. |

Typical errors use `{"detail":"Record not found"}`. A 401 means credentials need attention. A 403 indicates denied origin or privilege. A 404 conceals records outside the account. A 409 indicates a state conflict. The upload size limit returns 413, validation returns 422, and rate limiting returns 429. A missing mail service returns 503. Generator errors can produce 502. The OpenAPI snapshot is generated with `app.openapi()`. Several responses are plain dictionaries, so the examples and endpoint tests supplement that schema.
