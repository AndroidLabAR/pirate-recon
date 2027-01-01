"""Research commands: plan, recon, hooks, matrix, objections, gap, vet, poach, mentions, diff, export."""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
import time

from .catalog import ENDPOINTS, PLATFORMS, build_body, endpoint_for, posted_within
from .client import BUDGET, DAILY, DAILY_TOTAL, HOURLY, Client, LimitReached, NotFound, PirateError
from .normalize import next_cursor, normalize, normalize_rows, profile_of, rows, transcript_text
from .store import next_utc_midnight, utc_day_start

PATTERNS = [
    ("provocation", r"\b(stop|never|mistake|wrong|nobody tells|don'?t|lie|myth)\b|توقف|لا تفعل|خطأ"),
    ("proof", r"(\d+\s?%|\$\d|i made|in \d+ days|results|before and after|نتيجة|نتائج)"),
    ("promise", r"\b(how to|here'?s how|the way to|the only|learn)\b|كيف|طريقة|الطريقة"),
    ("curiosity", r"[?؟]|\b(why|what happens|what if|did you know)\b|لماذا|هل تعلم|ماذا لو"),
    ("stunt", r"\b(i gave|i let|i tried|i built|i quit|i tested)\b|جربت|بنيت|تركت"),
    ("story", r"\b(story|when i|years ago|i used to)\b|قصة|كنت"),
]

OBJECTION_PHRASES = ["switched from", "stopped using", "alternative to", "worth it",
                     "waste of money", "cancelled", "regret"]

SWITCH_MARKERS = re.compile(
    r"switch|stopped|alternative|instead|cancel|regret|waste|refund|scam|disappoint|not worth|"
    r"بديل|ندمت|ما يستاهل|ألغيت", re.I)


def classify(line: str) -> str:
    low = line.lower()
    for name, pat in PATTERNS:
        if re.search(pat, low):
            return name
    return "flat"


def first_sentence(text: str, limit: int = 200) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return ""
    parts = re.split(r"(?<=[.!?؟])\s+", text)
    return parts[0][:limit]


def short_query(q: str, max_words: int = 3) -> str:
    """Reddit free search matches posts containing every word: keep queries short."""
    words = q.split()
    return " ".join(words[:max_words])


class Ctx:
    def __init__(self, store, client: Client, args):
        self.store = store
        self.client = client
        self.args = args

    def call(self, endpoint: str, logical: dict, extra: dict | None = None, ttl=None):
        body = build_body(endpoint, logical, extra)
        return self.client.call(endpoint, body, ttl=ttl, refresh=getattr(self.args, "refresh", False))

    def safe(self, endpoint: str, logical: dict, extra: dict | None = None, ttl=None):
        """Like call(), but a 404/empty result returns None instead of aborting."""
        try:
            return self.call(endpoint, logical, extra, ttl)
        except NotFound as e:
            if getattr(self.args, "verbose", False):
                print(f"  (تم التخطي) {e}", file=sys.stderr)
            return None


def _platforms(arg: str | None, default=("tiktok", "youtube")) -> list[str]:
    if not arg or arg == "all":
        return list(default)
    plats = [p.strip() for p in arg.split(",") if p.strip()]
    for p in plats:
        if p not in PLATFORMS:
            raise PirateError(f"منصة غير معروفة: {p}. الخيارات: {', '.join(PLATFORMS)}")
    return plats


def _need(value, name: str) -> str:
    if not value:
        raise PirateError(f"مطلوب {name}")
    return value


def fmt(n) -> str:
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


# ---------------------------------------------------------------- plan
def cmd_plan(ctx: Ctx) -> None:
    a = ctx.args
    u = ctx.store.usage()
    keys = len(ctx.client.keys)
    reset_min = int((next_utc_midnight() - time.time()) // 60)
    print("الميزانية اليومية حسب الفئة:")
    for k, v in BUDGET.items():
        used = u["by_category"].get(k, 0)
        print(f"  {k:12} {v:>4}   مستخدم اليوم: {used}")
    print(f"  {'المجموع':12} {sum(BUDGET.values()):>4}/{DAILY}")
    lookup = u["by_category"].get("lookup", 0)
    print(f"  {'lookup':12} {'—':>4}   مستخدم اليوم: {lookup}  (بروفايل/منشورات/فيديو — ضمن الحد اليومي فقط)")
    print()
    print(f"الاستخدام الفعلي (محسوب محليًا، النتائج الفارغة لا تُحتسب):")
    print(f"  آخر ساعة : {u['hour']}/{HOURLY * max(1, keys)}")
    print(f"  اليوم UTC: {u['day']}/{DAILY * max(1, keys)}  (إجمالي الأدوات المجانية {DAILY_TOTAL})")
    print(f"  فارغة/غير محتسبة اليوم: {u['uncounted_today']}")
    print(f"  التصفير اليومي بعد {reset_min // 60}س {reset_min % 60}د (00:00 UTC = 03:00 بتوقيت الرياض)")
    print(f"  المفاتيح المضبوطة: {keys}" + (" (MONID_KEY_2 احتياطي)" if keys > 1 else ""))
    total, empty = ctx.store.cache_stats()
    print(f"  الكاش: {total} رد ({empty} فارغ) في {ctx.store.path}")
    if a.niche:
        print(f"\nتقدير جولة كاملة على '{a.niche}':")
        print(f"  recon ~3 | hooks ~2 + حتى {a.top} من النصوص المفرّغة | objections 7 | gap 1 + حتى 10 تعليقات")
        print("  vet 2 لكل حساب | poach 1 + حتى 10 تعليقات | mentions 3")


# ---------------------------------------------------------------- recon
def cmd_recon(ctx: Ctx) -> None:
    a = ctx.args
    niche = _need(a.niche, "النيش: pirate recon \"meal prep\"")
    plats = _platforms(a.plat, ("tiktok", "youtube", "reddit"))
    print(f"# خريطة: {niche}")
    terrain: list[dict] = []
    creators: dict[str, int] = {}
    subs: dict[str, int] = {}
    for plat in plats:
        if plat == "reddit":
            data = ctx.safe("/free/reddit/search", {"query": short_query(niche), "sort": "top",
                                                    "posted_within": posted_within("reddit", a.days),
                                                    "limit": 25})
            for r in normalize_rows(data, "reddit"):
                if r["subreddit"]:
                    subs[r["subreddit"]] = subs.get(r["subreddit"], 0) + 1
                terrain.append(r)
            continue
        sort = "views" if plat == "tiktok" else None
        data = ctx.safe(endpoint_for("search", plat), {"query": niche, "sort": sort,
                                                       "posted_within": posted_within(plat, a.days),
                                                       "limit": 30})
        for r in normalize_rows(data, plat):
            if r["author"]:
                creators[r["author"]] = creators.get(r["author"], 0) + 1
            terrain.append(r)

    now = time.time()
    ctx.store.db.executemany(
        "insert into terrain(niche, kind, platform, ref, author, title, views, likes, score, subreddit, meta, ts)"
        " values(?,?,?,?,?,?,?,?,?,?,?,?)",
        [(niche, "sub" if r["platform"] == "reddit" else "post", r["platform"], r["url"], r["author"],
          (r["title"] or r["text"])[:200], r["views"], r["likes"], r["likes"], r["subreddit"],
          json.dumps({"posted_at": r["posted_at"], "comments": r["comments"]}, ensure_ascii=False), now)
         for r in terrain])
    ctx.store.execute("insert into snapshots(kind, ref, n, ts) values('terrain',?,?,?)",
                      (niche, len(terrain), now))

    vids = sorted([r for r in terrain if r["platform"] != "reddit"], key=lambda r: -r["views"])
    reds = sorted([r for r in terrain if r["platform"] == "reddit"], key=lambda r: -r["likes"])
    print(f"عناصر: {len(terrain)} | حسابات: {len(creators)} | سبرديتات: {len(subs)}")
    if creators:
        print("\nالحسابات الأكثر تكرارًا:")
        for c, n in sorted(creators.items(), key=lambda x: -x[1])[:a.top]:
            print(f"  ×{n}  @{c}")
    if vids:
        print("\nأعلى الفيديوهات مشاهدة:")
        for r in vids[:a.top]:
            print(f"  {r['views']:>11,}  [{r['platform']:7}] @{(r['author'] or '?'):20.20} "
                  f"{(r['title'] or r['text'])[:70]}  {r['url']}")
    if subs:
        print("\nالسبرديتات:")
        for s, n in sorted(subs.items(), key=lambda x: -x[1])[:a.top]:
            print(f"  ×{n}  r/{s}")
    if reds:
        print("\nأعلى منشورات ريديت:")
        for r in reds[:a.top]:
            print(f"  ▲{r['likes']:<6} r/{r['subreddit']:<18.18} {r['title'][:80]}  {r['url']}")
    if not terrain:
        print("لا نتائج. وسّع الاستعلام (كلمات أقل/أعم) بدل تكراره — النتيجة الفارغة لا تُحتسب لكن لا تفيدك.")


# ---------------------------------------------------------------- hooks
def cmd_hooks(ctx: Ctx) -> None:
    a = ctx.args
    niche = _need(a.niche, "النيش: pirate hooks \"meal prep\"")
    plats = [p for p in _platforms(a.plat, ("tiktok", "youtube")) if p != "reddit"]
    vids: list[dict] = []
    for plat in plats:
        data = ctx.safe(endpoint_for("search", plat), {
            "query": niche, "sort": "views" if plat == "tiktok" else None,
            "posted_within": posted_within(plat, a.days), "limit": max(a.top, 10)})
        vids += normalize_rows(data, plat)
    vids = sorted(vids, key=lambda r: -r["views"])[:a.top]
    if not vids:
        print("لا فيديوهات. وسّع الاستعلام.")
        return
    saved = 0
    for v in vids:
        plat = v["platform"]
        target = v["url"] or v["id"]
        data = ctx.safe(endpoint_for("transcript", plat), {"video": target, "language": a.lang},
                        ttl=86400)
        text = transcript_text(data)
        source = "transcript"
        if not text:
            text = v["title"] or v["text"]
            source = "caption"
        first = first_sentence(text)
        if not first:
            continue
        p = classify(first)
        ctx.store.execute(
            "insert into hooks(niche, platform, ref, author, line, pattern, views, likes, ts)"
            " values(?,?,?,?,?,?,?,?,?)",
            (niche, plat, target, v["author"], first, p, v["views"], v["likes"], time.time()))
        saved += 1
        tag = "" if source == "transcript" else " (من الوصف)"
        print(f"[{p:11}] {v['views']:>11,}  {first}{tag}")
    print(f"\nمحفوظ: {saved} hook. شغّل: pirate matrix")


# ---------------------------------------------------------------- matrix
def cmd_matrix(ctx: Ctx) -> None:
    a = ctx.args
    where, args = ("where niche=?", (a.niche,)) if a.niche else ("", ())
    rows_ = ctx.store.query(
        f"select pattern, count(*), avg(views), max(views) from hooks {where} group by pattern", args)
    if not rows_:
        print("لا توجد hooks محفوظة. شغّل أولًا: pirate hooks \"<niche>\"")
        return
    overall = ctx.store.query(f"select avg(views), count(*) from hooks {where}", args)[0]
    base = overall[0] or 0
    top_avg = max((r[2] or 0) for r in rows_) or 1
    print(f"الحكم: متوسط المشاهدات لكل نمط hook" + (f" — {a.niche}" if a.niche else ""))
    print(f"خط الأساس (متوسط الكل): {fmt(base)} | العدد: {overall[1]}")
    print(f"{'النمط':12} {'n':>3} {'المتوسط':>11} {'الأعلى':>11}  الحكم")
    for p, n, avg, mx in sorted(rows_, key=lambda r: -(r[2] or 0)):
        avg = avg or 0
        bar = "#" * int(round(avg / top_avg * 30))
        verdict = "فائز" if avg >= base else "تحت خط الأساس — يُستبعد"
        print(f"{p:12} {n:>3} {fmt(avg):>11} {fmt(mx):>11}  {bar} {verdict}")


# ---------------------------------------------------------------- objections
def cmd_objections(ctx: Ctx) -> None:
    a = ctx.args
    niche = _need(a.niche, "النيش: pirate objections \"meal prep\"")
    base = short_query(niche, 2)
    phrases = [p.strip() for p in a.phrases.split(",")] if a.phrases else OBJECTION_PHRASES
    found = 0
    for ph in phrases:
        q = f"{base} {ph}".strip()
        data = ctx.safe("/free/reddit/search", {"query": q, "sort": "top",
                                                "posted_within": posted_within("reddit", a.days),
                                                "limit": 25})
        n = 0
        for r in normalize_rows(data, "reddit"):
            ctx.store.execute(
                "insert into objections(niche, phrase, sub, title, score, url, kind, ts) values(?,?,?,?,?,?,?,?)",
                (niche, ph, r["subreddit"], r["title"], r["likes"], r["url"], "objection", time.time()))
            n += 1
        found += n
        print(f"  {ph:16} {n}")
    print(f"\nمحفوظ: {found} — أعلى الاعتراضات:")
    for ph, sub, t, s, u in ctx.store.query(
            "select phrase, sub, title, score, url from objections where niche=? and kind='objection'"
            " order by score desc limit ?", (niche, a.top)):
        print(f"  ▲{s:<6} r/{sub:<18.18} [{ph}] {t[:80]}  {u}")


# ---------------------------------------------------------------- gap
def cmd_gap(ctx: Ctx) -> None:
    a = ctx.args
    niche = _need(a.niche, "النيش: pirate gap \"meal prep\"")
    data = ctx.safe("/free/reddit/search", {"query": short_query(niche), "sort": "top",
                                            "posted_within": posted_within("reddit", a.days), "limit": 25})
    posts = sorted(normalize_rows(data, "reddit"), key=lambda r: -r["likes"])[:max(1, a.posts)]
    seen: dict[str, dict] = {}
    for p in posts:
        target = p["url"] or p["id"]
        cdata = ctx.safe("/free/reddit/comments", {"post": target, "limit": 25})
        for c in normalize_rows(cdata, "reddit", "comment"):
            t = c["text"].strip()
            if ("?" in t or "؟" in t) and 10 < len(t) < 300:
                key = re.sub(r"\s+", " ", t[:160].lower())
                e = seen.setdefault(key, {"text": t[:160], "n": 0, "likes": 0, "url": target})
                e["n"] += 1
                e["likes"] += c["likes"]
    if not seen:
        print("لم أجد أسئلة في التعليقات. جرّب نيشًا أوسع أو --posts أكثر.")
        return
    ranked = sorted(seen.values(), key=lambda e: (-e["n"], -e["likes"]))[:a.top]
    ctx.store.execute("delete from gaps where niche=?", (niche,))
    for e in ranked:
        ctx.store.execute("insert into gaps(niche, question, n, likes, url, ts) values(?,?,?,?,?,?)",
                          (niche, e["text"], e["n"], e["likes"], e["url"], time.time()))
    print(f"فجوة الطلب — أسئلة متكررة في تعليقات ريديت ({len(posts)} منشور):")
    for e in ranked:
        print(f"  ×{e['n']}  ▲{e['likes']:<5} {e['text']}")


# ---------------------------------------------------------------- vet
def cmd_vet(ctx: Ctx) -> None:
    a = ctx.args
    handle = _need(a.handle or a.niche, "--handle <الحساب>")
    handle = handle.lstrip("@")
    plat = a.plat if a.plat and a.plat != "all" else "tiktok"
    if plat not in PLATFORMS:
        raise PirateError(f"منصة غير معروفة: {plat}")
    prof_ep = endpoint_for("profile", plat)
    posts_ep = endpoint_for("posts", plat)
    prof = profile_of(ctx.safe(prof_ep, {"handle": handle}), plat)
    if plat == "reddit":
        print(f"u/{handle} [reddit]")
        print(f"  الاسم: {prof['display_name']} | كارما: منشورات {prof['raw'].get('postKarma', '?')} / "
              f"تعليقات {prof['raw'].get('commentKarma', '?')}")
        print(f"  انضم: {prof['raw'].get('joinedAt', '?')} | موثّق: {'نعم' if prof['verified'] else 'لا'}")
        print(f"  النبذة: {prof['bio'][:200]}")
        print("  ملاحظة: ريديت لا يعطي منشورات المستخدم في الأدوات المجانية؛ قيّم الحساب يدويًا.")
        ctx.store.execute(
            "insert into vetting(platform, handle, followers, median_views, max_views, min_views, engagement, spike, verdict, ts)"
            " values(?,?,?,?,?,?,?,?,?,?)", (plat, handle, prof["karma"], 0, 0, 0, 0, 0, "reddit-karma", time.time()))
        return

    logical = {"handle": handle, "limit": 30}
    vids: list[dict] = []
    cursor = None
    pages = 3 if plat == "tiktok" else 1
    for _ in range(pages):
        if cursor:
            logical["cursor"] = cursor
        data = ctx.safe(posts_ep, logical)
        if data is None:
            break
        vids += normalize_rows(data, plat)
        cursor = next_cursor(data)
        if not cursor or plat != "tiktok":
            break
    if not vids:
        print(f"@{handle} [{plat}] — لا منشورات متاحة.")
        return
    vs = sorted(v["views"] for v in vids)
    med = statistics.median(vs)
    tot = sum(vs) or 1
    likes = sum(v["likes"] for v in vids)
    comments = sum(v["comments"] for v in vids)
    engagement = (likes + comments) / tot if tot else 0
    spike = vs[-1] / max(1, med)
    followers = prof["followers"]
    ratio = med / followers if followers else 0
    flags = []
    if spike > 8:
        flags.append("تقلب عالي — فيديو واحد أعلى من الوسيط بأكثر من 8x")
    if followers and ratio < 0.02:
        flags.append("وسيط المشاهدات أقل من 2% من المتابعين — جمهور خامل محتمل")
    if engagement < 0.01:
        flags.append("تفاعل أقل من 1% من المشاهدات")
    if len(vs) < 5:
        flags.append("عينة صغيرة")
    verdict = "اشتباه" if len([f for f in flags if "صغيرة" not in f]) >= 1 else "طبيعي"
    print(f"@{handle} [{plat}] {prof['display_name']}" + (" ✓" if prof["verified"] else ""))
    print(f"  متابعون: {fmt(followers)} | منشورات الحساب: {fmt(prof['posts_count'])} | مفحوص: {len(vs)}")
    print(f"  وسيط مشاهدات: {fmt(med)} | أعلى: {fmt(vs[-1])} | أدنى: {fmt(vs[0])}")
    print(f"  التفاعل (إعجاب + تعليق) / المشاهدات: {engagement:.2%}")
    if followers:
        print(f"  وسيط/متابعين: {ratio:.2%}")
    print(f"  تباين: {spike:.1f}x  → {verdict}")
    for f in flags:
        print(f"  ! {f}")
    if prof["bio"]:
        print(f"  النبذة: {prof['bio'][:160]}")
    print("  أي رقم يذهب للعميل يمر على عين بشرية.")
    ctx.store.execute(
        "insert into vetting(platform, handle, followers, median_views, max_views, min_views, engagement, spike, verdict, ts)"
        " values(?,?,?,?,?,?,?,?,?,?)",
        (plat, handle, followers, med, vs[-1], vs[0], engagement, spike, verdict, time.time()))


# ---------------------------------------------------------------- poach
def cmd_poach(ctx: Ctx) -> None:
    a = ctx.args
    comp = _need(a.niche or a.competitor, "اسم المنافس: pirate poach \"competitor\"")
    plats = [p for p in _platforms(a.plat, ("tiktok", "youtube")) if p != "reddit"] or ["tiktok"]
    total = 0
    for plat in plats:
        data = ctx.safe(endpoint_for("search", plat), {"query": comp, "sort": "views" if plat == "tiktok" else None,
                                                       "posted_within": posted_within(plat, a.days),
                                                       "limit": max(a.top, 10)})
        vids = sorted(normalize_rows(data, plat), key=lambda r: -r["views"])[:a.top]
        print(f"# {plat}: {len(vids)} فيديو عن '{comp}'")
        for v in vids:
            target = v["url"] or v["id"]
            cdata = ctx.safe(endpoint_for("comments", plat), {"video": target, "limit": 20})
            picked = 0
            for c in normalize_rows(cdata, plat, "comment"):
                txt = c["text"].strip()
                if len(txt) > 40 or "?" in txt or "؟" in txt or SWITCH_MARKERS.search(txt):
                    print(f"  ▲{c['likes']:<5} @{c['author']}: {txt[:140]}")
                    ctx.store.execute(
                        "insert into poach(competitor, platform, author, text, likes, url, ts) values(?,?,?,?,?,?,?)",
                        (comp, plat, c["author"], txt[:500], c["likes"], target, time.time()))
                    picked += 1
                    total += 1
            if picked == 0 and cdata is not None:
                print(f"  (لا تعليقات مفيدة) {target}")
    print(f"\nمحفوظ: {total} تعليق")


# ---------------------------------------------------------------- mentions / diff
def cmd_mentions(ctx: Ctx) -> None:
    a = ctx.args
    brand = _need(a.niche or a.brand or a.ref, "العلامة: pirate mentions \"brand\"")
    plats = _platforms(a.plat, ("reddit", "tiktok", "youtube"))
    hits = 0
    now = time.time()
    for plat in plats:
        q = short_query(brand) if plat == "reddit" else brand
        data = ctx.safe(endpoint_for("search", plat), {"query": q, "sort": "new",
                                                       "posted_within": posted_within(plat, a.days),
                                                       "limit": 25})
        rs = normalize_rows(data, plat)
        print(f"# {plat}: {len(rs)}")
        for r in rs:
            hits += 1
            title = (r["title"] or r["text"])[:100]
            print(f"  {title}  {r['url']}")
            ctx.store.execute(
                "insert into mentions(brand, platform, title, url, author, views, ts) values(?,?,?,?,?,?,?)",
                (brand, plat, title, r["url"], r["author"], r["views"], now))
    ctx.store.execute("insert into snapshots(kind, ref, n, ts) values('mentions',?,?,?)", (brand, hits, now))
    print(f"إجمالي: {hits}")


def cmd_diff(ctx: Ctx) -> None:
    a = ctx.args
    ref = _need(a.niche or a.ref or a.brand, "المرجع: pirate diff \"brand\"")
    kind = a.kind
    if kind:
        prev = ctx.store.query("select n, ts, kind from snapshots where ref=? and kind=? order by ts desc limit 2",
                               (ref, kind))
    else:
        prev = ctx.store.query("select n, ts, kind from snapshots where ref=? order by ts desc limit 2", (ref,))
    if len(prev) < 2:
        print("لقطات غير كافية — كرّر recon أو mentions لنفس المرجع.")
        return
    if prev[0][2] != prev[1][2]:
        print(f"تنبيه: اللقطتان من نوعين مختلفين ({prev[1][2]} و {prev[0][2]}). استخدم --kind mentions أو --kind terrain.")
    d = prev[0][0] - prev[1][0]
    t0 = time.strftime("%Y-%m-%d %H:%M", time.localtime(prev[1][1]))
    t1 = time.strftime("%Y-%m-%d %H:%M", time.localtime(prev[0][1]))
    pct = f" ({d / prev[1][0]:+.0%})" if prev[1][0] else ""
    print(f"{ref}: {prev[1][0]} -> {prev[0][0]}  (Δ {d:+d}){pct}   [{t0} → {t1}]")
    if a.kind in (None, "mentions"):
        runs = ctx.store.query("select distinct ts from mentions where brand=? order by ts desc limit 2", (ref,))
        if len(runs) == 2:
            old = {r[0] for r in ctx.store.query("select url from mentions where brand=? and ts=?", (ref, runs[1][0]))}
            new = ctx.store.query("select platform, title, url from mentions where brand=? and ts=?", (ref, runs[0][0]))
            fresh = [r for r in new if r[2] not in old]
            print(f"ذكر جديد منذ اللقطة السابقة: {len(fresh)}")
            for p, t, u in fresh[:a.top]:
                print(f"  [{p}] {t[:90]}  {u}")


# ---------------------------------------------------------------- export
EXPORTS = {
    "hooks": ("select niche, platform, ref as url, author, line, pattern, views, likes from hooks order by views desc", "niche"),
    "objections": ("select niche, phrase, sub, title, score, url, kind from objections order by score desc", "niche"),
    "terrain": ("select niche, kind, platform, ref as url, author, title, views, likes, subreddit from terrain order by views desc", "niche"),
    "gaps": ("select niche, question, n, likes, url from gaps order by n desc, likes desc", "niche"),
    "poach": ("select competitor, platform, author, text, likes, url from poach order by likes desc", "competitor"),
    "vet": ("select platform, handle, followers, median_views, max_views, min_views, engagement, spike, verdict from vetting order by ts desc", None),
    "mentions": ("select brand, platform, title, url, author, views, ts from mentions order by ts desc", "brand"),
    "snapshots": ("select kind, ref, n, ts from snapshots order by ts desc", "ref"),
}


def cmd_export(ctx: Ctx) -> None:
    a = ctx.args
    what = a.what or "hooks"
    if what not in EXPORTS:
        raise PirateError(f"--what يجب أن يكون أحد: {', '.join(EXPORTS)}")
    sql, filter_col = EXPORTS[what]
    rows_ = ctx.store.query(sql)
    cols = [d[0] for d in ctx.store.db.execute(sql).description]
    if a.niche and filter_col:
        idx = cols.index(filter_col)
        rows_ = [r for r in rows_ if r[idx] == a.niche]
    out = open(a.output, "w", newline="", encoding="utf-8") if a.output else sys.stdout
    try:
        if a.format == "json":
            json.dump([dict(zip(cols, r)) for r in rows_], out, ensure_ascii=False, indent=2)
            out.write("\n")
        else:
            w = csv.writer(out)
            w.writerow(cols)
            w.writerows(rows_)
    finally:
        if a.output:
            out.close()
            print(f"صُدّر {len(rows_)} صف إلى {a.output}", file=sys.stderr)


# ---------------------------------------------------------------- raw endpoints
def cmd_endpoints(ctx: Ctx) -> None:
    a = ctx.args
    if a.json:
        print(json.dumps(ENDPOINTS, ensure_ascii=False, indent=2))
        return
    print(f"{'endpoint':32} {'action':10} {'budget':10} params (✓ verified, ? assumed)")
    for ep, spec in ENDPOINTS.items():
        ps = []
        for logical, wire in spec["params"].items():
            mark = "✓" if wire in spec["verified"] else "?"
            ps.append(f"{wire}{mark}")
        mx = f" max {spec['max_limit']}" if spec.get("max_limit") else ""
        print(f"{ep:32} {spec['action']:10} {spec['category']:10} {', '.join(ps)}{mx}")
        print(f"{'':32} → {spec['returns']}")


def _parse_extra(pairs: list[str] | None) -> dict:
    extra = {}
    for p in pairs or []:
        if "=" not in p:
            raise PirateError(f"--param يجب أن يكون key=value: {p}")
        k, v = p.split("=", 1)
        try:
            extra[k] = json.loads(v)
        except ValueError:
            extra[k] = v
    return extra


def _emit(data, a, platform: str, kind: str) -> None:
    if a.json or data is None:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if kind == "transcript":
        text = transcript_text(data)
        print(text or json.dumps(data, ensure_ascii=False, indent=2))
        segs = data.get("segments") if isinstance(data, dict) else None
        if segs and a.segments:
            for s in segs:
                if isinstance(s, dict):
                    print(f"  {int(s.get('startMs', 0)) / 1000:7.1f}s  {s.get('text', '')}")
        return
    if kind == "profile":
        p = profile_of(data, platform)
        print(json.dumps({k: v for k, v in p.items() if k != "raw"}, ensure_ascii=False, indent=2))
        return
    rs = normalize_rows(data, platform, kind)
    if kind == "post" and len(rs) == 1:
        print(json.dumps({k: v for k, v in rs[0].items() if k != "raw"}, ensure_ascii=False, indent=2))
        return
    for r in rs:
        if kind == "comment":
            print(f"  ▲{r['likes']:<6} @{r['author']}: {r['text'][:200]}")
        else:
            metric = r["views"] or r["likes"]
            print(f"  {metric:>11,}  @{(r['author'] or r['subreddit'] or '?'):20.20} {(r['title'] or r['text'])[:80]}  {r['url']}")
    cur = next_cursor(data)
    if cur:
        print(f"  nextCursor: {cur}  (مرّره بـ --cursor)")
    print(f"  ({len(rs)} صف)")


def cmd_raw(ctx: Ctx) -> None:
    a = ctx.args
    action = a.cmd
    if action == "raw":
        ep = a.endpoint
        if ep not in ENDPOINTS:
            raise PirateError(f"مسار غير معروف: {ep}. المسارات: {', '.join(ENDPOINTS)}")
        body = _parse_extra(a.param)
        data = ctx.client.call(ep, body, refresh=a.refresh)
        spec = ENDPOINTS[ep]
        kind = spec["action"]
        _emit(data, a, spec["platform"], "post" if kind == "posts" else kind)
        return
    plat = a.platform
    if plat not in PLATFORMS:
        raise PirateError(f"منصة غير معروفة: {plat}")
    try:
        ep = endpoint_for(action, plat)
    except KeyError as e:
        raise PirateError(plat + " has no '" + action + "' endpoint (reddit has no transcript)") from None
    logical: dict = {}
    if action == "search":
        logical = {"query": _need(a.target, "كلمة البحث"), "limit": a.limit, "sort": a.sort,
                   "posted_within": a.posted_within or posted_within(plat, a.days)}
    elif action == "profile":
        logical = {"handle": _need(a.target, "الحساب").lstrip("@")}
    elif action == "posts":
        if plat == "reddit":
            logical = {"subreddit": _need(a.target, "السبرديت").removeprefix("r/"), "limit": a.limit,
                       "sort": a.sort or "hot", "posted_within": a.posted_within}
        else:
            logical = {"handle": _need(a.target, "الحساب").lstrip("@"), "limit": a.limit, "cursor": a.cursor}
    elif action in ("post", "comments", "transcript"):
        target = _need(a.target, "الرابط أو المعرّف")
        key = "post" if plat == "reddit" else "video"
        logical = {key: target}
        if action == "comments":
            logical["limit"] = a.limit
            logical["cursor"] = a.cursor
        if action == "transcript" and a.lang:
            logical["language"] = a.lang
    data = ctx.safe(ep, logical, _parse_extra(a.param))
    _emit(data, a, plat, action)


def cmd_cache(ctx: Ctx) -> None:
    a = ctx.args
    if a.clear:
        n = ctx.store.cache_clear()
        print(f"مُسح {n} رد من الكاش")
    else:
        total, empty = ctx.store.cache_stats()
        print(f"الكاش: {total} رد ({empty} فارغ) — {ctx.store.path}")
        for ep, n in ctx.store.query("select endpoint, count(*) from cache group by endpoint order by 2 desc"):
            print(f"  {ep:32} {n}")
