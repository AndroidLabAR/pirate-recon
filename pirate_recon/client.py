"""HTTP client for Monid's free social endpoints with cache, limits and budgets."""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request

from .catalog import API_URL, ENDPOINTS, PROVIDER, RUNS_URL
from .store import Store, next_utc_midnight, utc_day_start

UA = "pirate-recon/1.0 (+https://github.com)"

HOURLY = 50          # social calls per rolling hour
DAILY = 200          # social calls per UTC day
DAILY_TOTAL = 300    # all free sft tools per UTC day (we only call social, kept for safety)
BUDGET = {"search": 120, "transcript": 40, "comments": 40}

TTL_DEFAULT = 1800
TTL_TRANSCRIPT = 86400
TTL_PROFILE = 3600
TTL_EMPTY = 86400


class PirateError(Exception):
    """Friendly, user-facing error."""


class LimitReached(PirateError):
    pass


class NotFound(PirateError):
    """Target missing or no results (HTTP 404). Not counted against the free limit."""


def debug_enabled() -> bool:
    return os.environ.get("DEBUG", "").strip() not in ("", "0", "false", "no")


def _debug(*parts) -> None:
    if debug_enabled():
        print("[debug]", *parts, file=sys.stderr)


def load_keys() -> list[tuple[str, str]]:
    keys = []
    for label, env in (("key1", "MONID_KEY"), ("key2", "MONID_KEY_2")):
        val = os.environ.get(env, "").strip()
        if val and val not in [k for _, k in keys]:
            keys.append((label, val))
    if not keys:
        alias = os.environ.get("MONID_API_KEY", "").strip()
        if alias:
            keys.append(("key1", alias))
    return keys


def load_dotenv(path: str = ".env") -> None:
    """Minimal .env loader: KEY=VALUE lines, never overrides real environment."""
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[7:].strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def unwrap(data):
    """Return the provider payload from a Monid run envelope."""
    if isinstance(data, dict) and "output" in data and ("runId" in data or "status" in data or "provider" in data):
        return data["output"]
    return data


def is_empty(payload) -> bool:
    if payload is None:
        return True
    if isinstance(payload, list):
        return len(payload) == 0
    if isinstance(payload, dict):
        for k in ("videos", "posts", "comments", "results", "items", "data"):
            v = payload.get(k)
            if isinstance(v, list):
                return len(v) == 0
        return len(payload) == 0
    return False


class Client:
    def __init__(self, store: Store, keys: list[tuple[str, str]] | None = None,
                 transport=None, sleep=time.sleep, wait_on_limit: bool = False):
        self.store = store
        self.keys = keys if keys is not None else load_keys()
        self.transport = transport or self._http
        self.sleep = sleep
        self.wait_on_limit = wait_on_limit
        self.network_calls = 0
        self.cache_hits = 0

    # ----- limits -----
    def _check_limits(self, category: str) -> None:
        while True:
            u = self.store.usage()
            day_cap = DAILY
            problems = []
            if u["hour"] >= HOURLY:
                oldest = self.store.oldest_in_hour() or time.time()
                problems.append(("hourly", f"بلغت حد الساعة ({u['hour']}/{HOURLY}). "
                                 f"يتاح استدعاء بعد ~{int(max(0, oldest + 3600 - time.time()) // 60) + 1} دقيقة",
                                 oldest + 3600))
            if u["day"] >= day_cap:
                reset = next_utc_midnight()
                problems.append(("daily", f"بلغت الحد اليومي ({u['day']}/{day_cap}). "
                                 f"التصفير 00:00 UTC (بعد ~{int((reset - time.time()) // 60)} دقيقة)", reset))
            used_cat = u["by_category"].get(category, 0)
            if category in BUDGET and used_cat >= BUDGET[category]:
                reset = next_utc_midnight()
                problems.append(("budget", f"استهلكت ميزانية '{category}' اليوم ({used_cat}/{BUDGET[category]}). "
                                 f"التصفير 00:00 UTC", reset))
            if not problems:
                return
            if self.wait_on_limit and all(p[0] == "hourly" for p in problems):
                wait = max(5.0, min(p[2] for p in problems) - time.time() + 1)
                print(f"⏳ {problems[0][1]} — انتظار {int(wait)} ثانية", file=sys.stderr)
                self.sleep(wait)
                continue
            raise LimitReached(" | ".join(p[1] for p in problems))

    # ----- transport -----
    def _http(self, method: str, url: str, headers: dict, payload: bytes | None, timeout: int = 60):
        req = urllib.request.Request(url, data=payload, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, dict(resp.headers), raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace") if e.fp else ""
            return e.code, dict(e.headers or {}), raw
        except urllib.error.URLError as e:
            raise PirateError(f"تعذّر الاتصال بـ {url}: {e.reason}") from None

    def _poll(self, run_id: str, key: str) -> dict:
        headers = {"Authorization": f"Bearer {key}", "Accept": "application/json", "User-Agent": UA}
        for _ in range(30):
            self.sleep(2)
            status, _, raw = self.transport("GET", RUNS_URL + run_id, headers, None)
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {}
            _debug("poll", run_id, status, raw[:2000])
            if status >= 400:
                raise PirateError(f"فشل متابعة التشغيل {run_id}: HTTP {status}")
            if data.get("status") in ("COMPLETED", "FAILED", "TIMED_OUT", "STOPPED", "BLOCKED"):
                return data
        raise PirateError(f"انتهت مهلة انتظار التشغيل {run_id}")

    # ----- main entry -----
    def call(self, endpoint: str, body: dict, ttl: float | None = None, refresh: bool = False):
        if endpoint not in ENDPOINTS:
            raise PirateError(f"مسار غير معروف: {endpoint}. استخدم 'pirate endpoints' لعرض المسارات.")
        spec = ENDPOINTS[endpoint]
        category = spec["category"]
        if ttl is None:
            ttl = TTL_TRANSCRIPT if category == "transcript" else (
                TTL_PROFILE if spec["action"] in ("profile", "posts") else TTL_DEFAULT)
        cache_key = hashlib.sha256(
            (endpoint + "?" + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
        if not refresh:
            hit = self.store.cache_get(cache_key, TTL_EMPTY if False else ttl)
            if hit is not None:
                data, empty = hit
                self.cache_hits += 1
                _debug("cache hit", endpoint, json.dumps(body, ensure_ascii=False))
                if empty:
                    raise NotFound(f"لا نتائج (من الكاش): {endpoint}")
                return data
        if not self.keys:
            raise PirateError("لا يوجد مفتاح. نفّذ: export MONID_KEY=... (احصل عليه من https://app.monid.ai)")

        last_err: Exception | None = None
        for label, key in self.keys:
            try:
                return self._call_with_key(endpoint, body, category, cache_key, label, key)
            except LimitReached as e:
                last_err = e
                _debug("key", label, "limited:", e)
                continue
        raise last_err or PirateError("تعذّر تنفيذ الطلب")

    def _call_with_key(self, endpoint, body, category, cache_key, label, key):
        self._check_limits(category)
        payload_obj = {"provider": PROVIDER, "endpoint": endpoint, "maxCost": 0, "input": {"body": body}}
        payload = json.dumps(payload_obj).encode()
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                   "Accept": "application/json", "User-Agent": UA}
        _debug("->", "POST", API_URL, json.dumps(payload_obj, ensure_ascii=False))
        call_id = self.store.record_call(endpoint, category, label)
        self.network_calls += 1
        attempt = 0
        while True:
            attempt += 1
            status, resp_headers, raw = self.transport("POST", API_URL, headers, payload)
            _debug("<-", status, raw[:6000])
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {"raw": raw}

            if status == 202 and isinstance(data, dict) and data.get("runId"):
                data = self._poll(data["runId"], key)
                status = 200

            if status in (200, 201):
                run_status = data.get("status") if isinstance(data, dict) else None
                if run_status in ("FAILED", "TIMED_OUT", "BLOCKED", "STOPPED"):
                    self.store.uncount_call(call_id)
                    raise PirateError(f"فشل التشغيل ({run_status}) على {endpoint}: "
                                      f"{(data.get('reason') or data.get('message') or '')}")
                provider_status = ((data.get("providerResponse") or {}).get("httpStatus")
                                   if isinstance(data, dict) else None)
                if provider_status == 404:
                    status = 404
                elif provider_status and provider_status >= 400:
                    status = int(provider_status)
                else:
                    out = unwrap(data)
                    empty = is_empty(out)
                    if empty:
                        self.store.uncount_call(call_id)
                    self.store.cache_put(cache_key, endpoint, out, empty=empty)
                    if empty:
                        raise NotFound(f"لا نتائج: {endpoint} {json.dumps(body, ensure_ascii=False)}")
                    return out

            if status == 404:
                self.store.uncount_call(call_id)
                self.store.cache_put(cache_key, endpoint, None, empty=True)
                msg = data.get("message") if isinstance(data, dict) else ""
                raise NotFound(f"لا نتائج أو الهدف غير موجود (404): {endpoint} "
                               f"{json.dumps(body, ensure_ascii=False)} {msg or ''}".strip())

            if status == 429:
                self.store.uncount_call(call_id)
                retry = resp_headers.get("Retry-After") or resp_headers.get("retry-after")
                try:
                    retry_s = int(float(retry)) if retry else 65
                except ValueError:
                    retry_s = 65
                if self.wait_on_limit and attempt <= 3:
                    print(f"⏳ 429 من البوابة — انتظار {retry_s} ثانية", file=sys.stderr)
                    self.sleep(retry_s)
                    call_id = self.store.record_call(endpoint, category, label)
                    continue
                raise LimitReached(f"البوابة رفضت الطلب لتجاوز الحد (429 RATE_LIMITED). أعد المحاولة بعد {retry_s} ثانية.")

            if status in (500, 502, 503, 504) and attempt < 4:
                self.sleep(2 ** attempt + random.random())
                continue

            self.store.uncount_call(call_id)
            msg = ""
            if isinstance(data, dict):
                msg = str(data.get("message") or data.get("error") or "")[:300]
            if status in (401, 403):
                raise PirateError(f"المفتاح مرفوض (HTTP {status}). تحقق من MONID_KEY. {msg}")
            if status == 400:
                raise PirateError(f"طلب غير صالح (HTTP 400) على {endpoint}: {msg}. "
                                  "شغّل DEBUG=1 لرؤية الطلب الخام، وعدّل أسماء البارامترات عبر PIRATE_PARAM_MAP.")
            if status == 402:
                raise PirateError(f"البوابة طلبت رصيداً (HTTP 402): {msg}. تأكد أن المسار مجاني وأن maxCost=0.")
            if status == 410:
                raise PirateError(f"المسار أُلغي من البوابة (HTTP 410): {endpoint}")
            raise PirateError(f"HTTP {status} على {endpoint}: {msg}")
