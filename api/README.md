# API endpoints

`/api/data` refreshes the collected market data and serves a process-local
10-minute cache. Failed instruments and feeds are reported in `sources`; the
last good values are retained for failed items when available.

`/api/health` returns the snapshot age, active sources, and source-level status.
It uses the same collector and a process-local cache, and may initiate a refresh
when that cache expires. Separate serverless instances are not guaranteed to
share memory, so a health check can trigger its own refresh.

These Python functions require a serverless deployment that supports the
repository's `api/` functions (for example, Vercel). The GitHub Pages workflow
publishes the static site and does not host these endpoints. The in-memory
cache is per running function instance and is not durable across cold starts.
