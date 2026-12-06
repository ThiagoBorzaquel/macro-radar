from http.server import BaseHTTPRequestHandler
import datetime as dt
import json

from api.snapshot import get_snapshot


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            data = get_snapshot()
            updated = dt.datetime.fromisoformat(data["updated"])
            age = max(0, int((dt.datetime.now(dt.timezone.utc) - updated).total_seconds()))
            sources = data.get("sources", [])
            active = [
                source["name"] for source in sources
                if source["available"] > 0 and source["status"] in ("ok", "degraded")
            ]
            healthy = bool(data["quotes"] or data["macro"] or data["news"])
            status = "unavailable" if not healthy else (
                "degraded" if any(source["status"] != "ok" for source in sources) else "ok"
            )
            result = {
                "status": status,
                "snapshot_age_seconds": age,
                "updated": data["updated"],
                "active_sources": active,
                "sources": sources,
            }
            code = 200 if healthy else 503
        except Exception as exc:
            print("Falha ao verificar a saúde dos dados:", exc)
            result = {
                "status": "unavailable",
                "error": "Não foi possível verificar as fontes de dados",
                "active_sources": [],
                "sources": [],
            }
            code = 503

        body = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
