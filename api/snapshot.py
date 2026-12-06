import copy
import datetime as dt
import threading

from scripts.update import collect_data

_CACHE_SECONDS = 600
_snapshot = None
_snapshot_at = 0.0
_lock = threading.Lock()


def _merge_last_good(current, previous):
    if previous is None:
        return current

    merged = dict(current)
    sources = {source["name"]: dict(source) for source in current.get("sources", [])}
    old_sources = {source["name"]: source for source in previous.get("sources", [])}
    used_fallback = False

    for key, identity in (("quotes", "sym"), ("macro", "name")):
        failed = {
            item
            for source in sources.values()
            for item in source.get("failed_items", [])
        }
        old_items = {
            item[identity]: item
            for item in previous.get(key, [])
            if item[identity] in failed
        }
        fresh_items = {item[identity]: item for item in current.get(key, [])}
        if old_items:
            merged[key] = list(fresh_items.values()) + [
                item for name, item in old_items.items() if name not in fresh_items
            ]
            used_fallback = True

    failed_feeds = {
        item
        for source in sources.values()
        for item in source.get("failed_items", [])
    }
    if failed_feeds:
        fresh_news = list(current.get("news", []))
        existing = {item["title"].lower()[:60] for item in fresh_news}
        for item in previous.get("news", []):
            if item["source"] in failed_feeds and item["title"].lower()[:60] not in existing:
                fresh_news.append(item)
                existing.add(item["title"].lower()[:60])
                used_fallback = True
        merged["news"] = fresh_news

    for name, source in sources.items():
        if source.get("failed_items") and name in old_sources and old_sources[name].get("available", 0):
            source["stale"] = True

    if used_fallback:
        merged["updated"] = previous.get("updated", current["updated"])
    merged["sources"] = list(sources.values())
    return merged


def get_snapshot():
    global _snapshot, _snapshot_at
    with _lock:
        now = dt.datetime.now(dt.timezone.utc).timestamp()
        if _snapshot is not None and now - _snapshot_at < _CACHE_SECONDS:
            return copy.deepcopy(_snapshot)

        try:
            current = collect_data()
        except Exception as exc:
            print("Falha ao atualizar o snapshot:", exc)
            if _snapshot is None:
                raise
            current = copy.deepcopy(_snapshot)
            for source in current.get("sources", []):
                source["status"] = "error"
                source["stale"] = True
            _snapshot = current
            _snapshot_at = now
            return copy.deepcopy(_snapshot)

        if _snapshot is not None:
            current = _merge_last_good(current, _snapshot)
        if current["quotes"] or current["macro"] or current["news"]:
            _snapshot = current
            _snapshot_at = now
        return copy.deepcopy(current)
