"""Command-line interface for pirate-recon."""
from __future__ import annotations

import argparse
import sys

from . import __version__
from .client import Client, LimitReached, NotFound, PirateError, load_dotenv, load_keys
from .commands import (EXPORTS, Ctx, cmd_cache, cmd_diff, cmd_endpoints, cmd_export, cmd_gap,
                       cmd_hooks, cmd_matrix, cmd_mentions, cmd_objections, cmd_plan, cmd_poach,
                       cmd_raw, cmd_recon, cmd_vet)
from .store import Store

RESEARCH = {
    "plan": cmd_plan, "recon": cmd_recon, "hooks": cmd_hooks, "matrix": cmd_matrix,
    "objections": cmd_objections, "gap": cmd_gap, "vet": cmd_vet, "poach": cmd_poach,
    "mentions": cmd_mentions, "diff": cmd_diff, "export": cmd_export,
}
RAW = ("search", "profile", "posts", "post", "comments", "transcript", "raw")
NO_KEY = {"plan", "matrix", "export", "diff", "endpoints", "cache"}

EPILOG = """الترتيب الإلزامي:
  pirate plan
  pirate recon "meal prep" --top 20
  pirate hooks "meal prep" --top 8
  pirate matrix
  pirate objections "meal prep"
  pirate gap "meal prep" --top 20
  pirate vet --handle someone --plat tiktok
  pirate poach "competitor name"
  pirate mentions "brand" && pirate diff "brand"
  pirate export --what hooks > hooks.csv
"""


def _common(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--db", default=argparse.SUPPRESS, help="مسار قاعدة البيانات (افتراضيًا pirate.db أو PIRATE_DB)")
    sp.add_argument("--refresh", action="store_true", help="تجاهل الكاش")
    sp.add_argument("--wait", action="store_true", help="انتظر بدل التوقف عند بلوغ حد الساعة")
    sp.add_argument("-v", "--verbose", action="store_true", help="اعرض النتائج المتخطاة (404)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pirate", description="أداة استطلاع تسويقي: TikTok / Reddit / YouTube عبر freeapi.so (Monid)",
                                epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"pirate-recon {__version__}")
    p.add_argument("--db", help="مسار قاعدة البيانات (افتراضيًا pirate.db أو PIRATE_DB)")
    s = p.add_subparsers(dest="cmd", required=True, metavar="command")

    def research(name, help_):
        sp = s.add_parser(name, help=help_, description=help_)
        _common(sp)
        sp.add_argument("niche", nargs="?", default="", help="النيش / العلامة / المنافس / المرجع")
        sp.add_argument("--top", type=int, default=15)
        sp.add_argument("--days", type=int, default=30, help="نافذة زمنية بالأيام (تُحوّل إلى postedWithin)")
        sp.add_argument("--plat", default=None, help="tiktok | youtube | reddit | all أو قائمة بفواصل")
        sp.add_argument("--handle", help="الحساب (vet)")
        sp.add_argument("--brand", help="بديل عن كتابة الاسم بعد الأمر (mentions/diff)")
        sp.add_argument("--competitor", help="بديل عن كتابة الاسم بعد الأمر (poach)")
        sp.add_argument("--ref", help="بديل عن كتابة الاسم بعد الأمر (diff)")
        return sp

    research("plan", "يعرض الميزانية اليومية والاستخدام الفعلي")
    research("recon", "خريطة أعلى الحسابات والفيديوهات والسبرديتات")
    sp = research("hooks", "يسحب transcripts لأعلى الفيديوهات ويصنف أول جملة (الـhook)")
    sp.add_argument("--lang", help="لغة النص المفرّغ في يوتيوب (language)")
    research("matrix", "متوسط المشاهدات لكل نمط hook مقابل خط الأساس")
    sp = research("objections", "بنك الاعتراضات من ريديت")
    sp.add_argument("--phrases", help="عبارات مخصصة مفصولة بفواصل")
    sp = research("gap", "فجوة الطلب: الأسئلة المتكررة في تعليقات ريديت")
    sp.add_argument("--posts", type=int, default=10, help="عدد منشورات ريديت التي تُقرأ تعليقاتها")
    research("vet", "فرز مؤثر: تفاعل حقيقي وتقلب المشاهدات")
    research("poach", "تعليقات جمهور المنافس (أسئلة واعتراضات وتحوّل)")
    research("mentions", "رصد الذكر على المنصات الثلاث + لقطة")
    sp = research("diff", "الفرق بين آخر لقطتين")
    sp.add_argument("--kind", choices=["mentions", "terrain"], help="نوع اللقطة")
    sp = research("export", "تصدير الجداول CSV/JSON")
    sp.add_argument("--what", choices=sorted(EXPORTS), default="hooks")
    sp.add_argument("--format", choices=["csv", "json"], default="csv")
    sp.add_argument("-o", "--output", help="ملف الإخراج (افتراضيًا stdout)")

    raw_help = {
        "search": "بحث خام: pirate search tiktok 'meal prep' --sort views --days 30",
        "profile": "بروفايل خام: pirate profile youtube @mkbhd",
        "posts": "منشورات حساب/سبرديت: pirate posts reddit SaaS --sort top",
        "post": "تفاصيل منشور/فيديو واحد: pirate post tiktok <url>",
        "comments": "تعليقات منشور/فيديو: pirate comments reddit <url>",
        "transcript": "النص المنطوق: pirate transcript youtube <url> --lang en",
    }
    for name in ("search", "profile", "posts", "post", "comments", "transcript"):
        sp = s.add_parser(name, help=raw_help[name], description=raw_help[name])
        _common(sp)
        sp.add_argument("platform", choices=["tiktok", "reddit", "youtube"])
        sp.add_argument("target", nargs="?", default="", help="كلمة البحث / الحساب / الرابط")
        sp.add_argument("--limit", type=int, default=None)
        sp.add_argument("--sort", default=None, help="views|likes|new|top|hot|relevance|comments")
        sp.add_argument("--days", type=int, default=0)
        sp.add_argument("--posted-within", dest="posted_within", default=None)
        sp.add_argument("--cursor", default=None)
        sp.add_argument("--lang", default=None)
        sp.add_argument("--segments", action="store_true", help="اعرض المقاطع الموقوتة")
        sp.add_argument("--json", action="store_true", help="اطبع الرد الخام JSON")
        sp.add_argument("--param", action="append", help="بارامتر إضافي key=value (يمر كما هو)")

    sp = s.add_parser("raw", help="استدعاء أي مسار مباشرة: pirate raw /free/reddit/user --param username=spez")
    _common(sp)
    sp.add_argument("endpoint")
    sp.add_argument("--param", action="append", help="key=value بأسماء البوابة")
    sp.add_argument("--json", action="store_true", default=True)
    sp.add_argument("--segments", action="store_true")

    sp = s.add_parser("endpoints", help="يعرض كل المسارات وبارامتراتها وما هو مؤكد منها")
    _common(sp)
    sp.add_argument("--json", action="store_true")

    sp = s.add_parser("cache", help="حالة الكاش أو مسحه")
    _common(sp)
    sp.add_argument("--clear", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    for attr, default in (("refresh", False), ("wait", False), ("verbose", False), ("niche", ""),
                          ("json", False), ("param", None), ("lang", None)):
        if not hasattr(args, attr):
            setattr(args, attr, default)
    store = Store(args.db)
    client = Client(store, wait_on_limit=args.wait)
    ctx = Ctx(store, client, args)
    try:
        if args.cmd in RESEARCH:
            RESEARCH[args.cmd](ctx)
        elif args.cmd in RAW:
            cmd_raw(ctx)
        elif args.cmd == "endpoints":
            cmd_endpoints(ctx)
        elif args.cmd == "cache":
            cmd_cache(ctx)
        return 0
    except LimitReached as e:
        print(f"⛔ {e}", file=sys.stderr)
        return 3
    except NotFound as e:
        print(f"∅ {e}", file=sys.stderr)
        return 4
    except PirateError as e:
        print(f"خطأ: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("أُلغي.", file=sys.stderr)
        return 130
    finally:
        store.close()


if __name__ == "__main__":
    sys.exit(main())
