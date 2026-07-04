# Scripts

## Windows local development

Start backend + frontend:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1
```

Start backend + frontend + worker:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1 -WithWorker
```

Check locally running backend/frontend services:

```powershell
cd <repo-root>
.\scripts\dev-check.ps1
```

## Docker Compose

```powershell
cd <repo-root>
.\scripts\docker-up.ps1
```

Check service status:

```powershell
cd <repo-root>
.\scripts\docker-status.ps1
```

Inspect logs:

```powershell
cd <repo-root>
.\scripts\docker-logs.ps1
.\scripts\docker-logs.ps1 -Services backend,worker -Tail 200
```

Stop the stack:

```powershell
cd <repo-root>
.\scripts\docker-down.ps1
```

## Smoke check

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1
```

If Windows PowerShell blocks local scripts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke-check.ps1
```

When auth is enabled:

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1 -BearerToken "<your-token>"
```

Custom session and message:

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1 -SessionId "demo-check" -Message "Please verify the async pipeline and summarize the result."
```

What it verifies:

- backend `/health`
- runtime readiness snapshot
- readiness endpoint
- tool catalog availability
- async chat submission and polling
- session replay availability after a completed run
- manual tool runner with the note tool
- frontend root page reachability

## If Docker is unavailable

Use the local dev launcher instead:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1
.\scripts\dev-up.ps1 -WithWorker
```
