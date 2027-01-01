<p align="center">
  <img src="docs/banner.svg" alt="pirate-recon terminal" width="960">
</p>

<p align="center">
  <a href="https://androidlabar.github.io/pirate-recon/"><b>🌐 صفحة المشروع · Landing page · 项目主页</b></a>
</p>

# PirateRecon 🏴‍☠️

**العربية** · [English](README.en.md) · [简体中文](README.zh.md)

أداة سطر أوامر (Python، بدون أي مكتبات خارجية) لأبحاث التسويق على السوشال ميديا عبر **freeapi.so** (مزوّد Monid، المزوّد الداخلي `sft`): تفكيك محتوى المنافسين (hooks)، صوت العميل واعتراضاته من ريديت، فرز المؤثرين قبل التعاقد، ورصد الذكر والترند — على **TikTok وReddit وYouTube**، وبمفتاح واحد `MONID_KEY`.

تغطي الأداة **كل المسارات الـ17** المذكورة في صفحات freeapi.so: بحث، بروفايل، منشورات، منشور واحد، تعليقات، وtranscript لكل منصة (ريديت ليس له transcript).

---

## صفحة المشروع

صفحة تعريفية قصيرة بالمشروع: [https://androidlabar.github.io/pirate-recon/](https://androidlabar.github.io/pirate-recon/).

لتفعيل GitHub Pages:

1. ارفع المستودع إلى GitHub.
2. افتح **Settings** ثم **Pages**.
3. في **Build and deployment** اختر **Deploy from a branch**.
4. اختر الفرع **main** والمجلد **/docs** ثم اضغط **Save**.
5. بعد دقيقة أو دقيقتين ستكون الصفحة متاحة على الرابط أعلاه.

الصفحة ملف واحد `docs/index.html` بدون خطوة بناء، وتختار اللغة تلقائيًا (العربية أو الإنجليزية أو الصينية) حسب لغة المتصفح، أو حسب ما تكتبه في الطرفية.

## ماذا تفعل؟

| الفائدة | الأوامر |
|---|---|
| تفكيك محتوى المنافسين (hooks وبنية وتكرارات) | `recon` · `hooks` · `matrix` |
| صوت العميل من ريديت (اعتراضات، أسباب تحوّل، لغة المستخدم) | `objections` · `gap` |
| فرز المؤثرين قبل التعاقد (تفاعل حقيقي، تقلب المشاهدات) | `vet` |
| تعليقات جمهور المنافس | `poach` |
| رصد الترند والذكر | `mentions` · `diff` |
| تصدير النتائج | `export` |
| وصول مباشر لكل مسار | `search` · `profile` · `posts` · `post` · `comments` · `transcript` · `raw` · `endpoints` |

لا تعطيك: بيانات إعلانات، ديموغرافيا، أو تحليلات حسابك. الحدود تجعلها أداة **عيّنات** وليست زاحفًا كاملًا، والأرقام قد تكون متأخرة.

## التثبيت

يتطلب Python 3.9 أو أحدث. لا توجد اعتماديات.

```bash
git clone https://github.com/AndroidLabAR/pirate-recon.git
cd pirate-recon
python3 pirate.py plan
# أو بعد التثبيت كحزمة:
pip install .
pirate plan
```

## التشغيل على Android وTermux

تعمل الأداة على الجوال من **Termux** لأنها Python وبدون مكتبات خارجية، وتحتاج إنترنت ومفتاح `MONID_KEY`:

```bash
pkg install python git
git clone https://github.com/AndroidLabAR/pirate-recon.git
cd pirate-recon
python3 pirate.py plan
```

## المفتاح

احصل على مفتاح Monid من <https://app.monid.ai> ثم:

```bash
export MONID_KEY=your_key_here
# اختياري: مفتاح ثانٍ احتياطي يُجرَّب إذا رفضت البوابة الأول بـ 429
export MONID_KEY_2=another_key
```

يمكن وضع المتغيرات في ملف `.env` بجانب مكان التشغيل (انظر `.env.example`). لا يوجد أي مفتاح مكتوب داخل الكود. `MONID_API_KEY` مقبول كاسم بديل.

## الترتيب الإلزامي

```bash
python3 pirate.py plan                          # يعرض الميزانية اليومية والاستخدام
python3 pirate.py recon "meal prep" --top 20    # 1 الاستطلاع
python3 pirate.py hooks "meal prep" --top 8     # 2 الـhooks من الـtranscripts
python3 pirate.py matrix                        # 3 الحكم: متوسط المشاهدات لكل نمط
python3 pirate.py objections "meal prep"        # 4 بنك الاعتراضات
python3 pirate.py gap "meal prep" --top 20      # 5 فجوة الطلب (ثقيل)
python3 pirate.py vet --handle someone --plat tiktok
python3 pirate.py poach "competitor name"       # ثقيل: بعد الاستطلاع
python3 pirate.py mentions "brand" && python3 pirate.py diff "brand"
python3 pirate.py export --what hooks > hooks.csv
```

## الأوامر

خيارات مشتركة: `--refresh` تجاهل الكاش · `--wait` انتظر بدل التوقف عند حد الساعة · `-v` اعرض الطلبات المتخطاة · `--db PATH` مسار قاعدة البيانات (أو `PIRATE_DB`).

### أوامر البحث

- `plan [niche]` — الميزانية اليومية (120 بحث / 40 transcript / 40 تعليق)، والاستخدام الفعلي في آخر ساعة واليوم (UTC)، وحالة الكاش.
- `recon <niche> [--top 20] [--days 30] [--plat tiktok,youtube,reddit]` — خريطة أعلى الحسابات والفيديوهات (TikTok + YouTube) والسبرديتات ومنشورات ريديت، ويحفظ لقطة `terrain`.
- `hooks <niche> [--top 8] [--lang en]` — يأخذ أعلى الفيديوهات مشاهدة، يسحب transcript كل منها (كاش 24 ساعة)، ويستخرج أول جملة ويصنفها: provocation / proof / promise / curiosity / stunt / story / flat. إذا لم يوجد transcript يستخدم الوصف ويعلّمه "(من الوصف)".
- `matrix [niche]` — متوسط المشاهدات لكل نمط hook مقارنة بخط الأساس (متوسط الكل)، ويحدد الفائز وما هو "تحت خط الأساس — يُستبعد".
- `objections <niche> [--phrases "a,b"]` — يبحث في ريديت عن النيش مع عبارات التحوّل والاعتراض: switched from, stopped using, alternative to, worth it, waste of money, cancelled, regret.
- `gap <niche> [--posts 10] [--top 20]` — يقرأ تعليقات أعلى منشورات ريديت ويجمع الأسئلة المتكررة (فجوة الطلب).
- `vet --handle <h> [--plat tiktok|youtube|reddit]` — بروفايل + منشورات الحساب: المتابعون، وسيط/أعلى/أدنى مشاهدات، التفاعل لكل مشاهدة، نسبة الوسيط للمتابعين، والتباين، مع إشارات اشتباه. لريديت يعرض الكارما وتاريخ الانضمام.
- `poach <competitor> [--top 10] [--plat tiktok,youtube]` — تعليقات أعلى فيديوهات المنافس: الأسئلة والتعليقات الطويلة وإشارات التحوّل.
- `mentions <brand> [--days 7]` — بحث الأحدث على المنصات الثلاث، ويحفظ لقطة.
- `diff <brand> [--kind mentions|terrain]` — الفرق بين آخر لقطتين، ويعرض الذكر الجديد منذ اللقطة السابقة.
- `export --what hooks|objections|terrain|gaps|poach|vet|mentions|snapshots [--format csv|json] [-o file] [niche]` — تصدير أي جدول.

### أوامر الوصول المباشر (كل منصة × كل نوع)

```bash
python3 pirate.py search tiktok "meal prep" --sort views --days 30 --limit 20
python3 pirate.py search reddit "meal prep" --sort top --days 30
python3 pirate.py search youtube "meal prep"
python3 pirate.py profile tiktok nasa
python3 pirate.py profile reddit spez
python3 pirate.py profile youtube @mkbhd
python3 pirate.py posts tiktok nasa --limit 10 [--cursor <nextCursor>]
python3 pirate.py posts reddit SaaS --sort hot
python3 pirate.py posts youtube @mkbhd
python3 pirate.py post tiktok "https://www.tiktok.com/@nasa/video/123"
python3 pirate.py post reddit "https://www.reddit.com/r/SaaS/comments/xyz/"
python3 pirate.py post youtube vFJOAuxasZU
python3 pirate.py comments tiktok "<video url>" --limit 20
python3 pirate.py comments reddit "<post url>" --limit 25 [--cursor <nextCursor>]
python3 pirate.py comments youtube vFJOAuxasZU
python3 pirate.py transcript tiktok "<video url>" --segments
python3 pirate.py transcript youtube vFJOAuxasZU --lang en
python3 pirate.py raw /free/reddit/subreddit-posts --param subreddit=SaaS --param sort=top
python3 pirate.py endpoints          # كل المسارات وبارامتراتها
python3 pirate.py cache [--clear]    # حالة الكاش أو مسحه
```

أضف `--json` لأي أمر مباشر لطباعة الرد الخام كما وصل.

## كيف تتصل الأداة بالخدمة

كل نداء هو `POST https://api.monid.ai/v1/run` بالمفتاح كـ Bearer، والجسم:

```json
{"provider": "sft", "endpoint": "/free/tiktok/search", "maxCost": 0,
 "input": {"body": {"query": "meal prep", "limit": 20, "postedWithin": "this-month", "sortBy": "most-liked"}}}
```

`maxCost: 0` يضمن ألا يُخصم أي رصيد حتى لو تغيّر سعر المسار. (صيغة المسودة `GET https://freeapi.so/free/...?q=` غير موثقة في صفحات freeapi.so؛ الصفحات تقول إن كل مسار هو POST إلى `api.monid.ai/v1/run`.)

### المسارات والبارامترات: مؤكد أم مفترض

| المسار | بارامترات مؤكدة من الوثائق/أمثلة Monid الرسمية | مفترضة (بالقياس) |
|---|---|---|
| `/free/tiktok/search` | `query`, `limit` (≤20), `postedWithin`, `sortBy` (most-liked / date-posted) | — |
| `/free/tiktok/profile` | `handle` | — |
| `/free/tiktok/videos` | `handle`, `limit` (≤10) | `cursor` |
| `/free/tiktok/video` | — | `video` |
| `/free/tiktok/comments` | يقبل رابط الفيديو (اسم الحقل غير معروض) | `video`, `limit` (≤20) |
| `/free/tiktok/transcript` | `video` | — |
| `/free/reddit/search` | `query`, `limit`, `postedWithin` | `sort` (الوثائق تذكر الترتيب دون اسم الحقل) |
| `/free/reddit/subreddit-posts` | — | `subreddit`, `limit`, `sort`, `postedWithin` |
| `/free/reddit/post` | — | `post` |
| `/free/reddit/comments` | `post`, `limit` (≤25) | `cursor` |
| `/free/reddit/user` | — | `username` |
| `/free/youtube/search` | `query`, `limit` (≤10) | — |
| `/free/youtube/video` | يقبل الرابط أو المعرّف | `video` |
| `/free/youtube/transcript` | `video` | `language` (الوثائق تذكر اختيار اللغة دون اسم الحقل) |
| `/free/youtube/comments` | `video`, `limit` (≤20) | — |
| `/free/youtube/channel` | `channel` | — |
| `/free/youtube/channel-videos` | `channel`, `limit` (≤10) | — |

المصادر: freeapi.so وfreeapi.so/tiktok و/reddit و/youtube، سجل Monid العام (`api.monid.ai/public/v1`) ، ومستودع مهارات Monid الرسمي (monid-ai/skills).

إذا رفضت البوابة اسم بارامتر (HTTP 400):

```bash
DEBUG=1 python3 pirate.py search reddit "meal prep" --json   # يطبع الطلب والرد الخام
export PIRATE_PARAM_MAP='{"/free/reddit/user": {"handle": "user"}}'  # غيّر اسم الحقل دون تعديل الكود
python3 pirate.py raw /free/reddit/user --param user=spez           # أو أرسل الأسماء كما هي
```

`rows()` مرن عمدًا ويقرأ `videos` و`posts` و`comments` و`items` و`data` وغيرها. إذا رجعت النتيجة صفرًا بشكل غير متوقع، شغّل `DEBUG=1` مرة واحدة وانظر الرد الخام.

## الكاش والحدود

- الكاش في `pirate.db`: 30 دقيقة افتراضيًا، ساعة للبروفايلات والمنشورات، **24 ساعة للـtranscripts**. النتائج الفارغة تُخزَّن أيضًا حتى لا تتكرر.
- الحدود الصلبة: **50/ساعة** و**200/يوم** على السوشال، و**300/يوم** لكل الأدوات المجانية. التصفير **00:00 UTC** (03:00 بتوقيت الرياض). النتائج الفارغة (404) لا تُحتسب، والأداة لا تحسبها.
- ميزانية الفئات يوميًا: **120 بحث / 40 transcript / 40 تعليق**. مسارات البروفايل والمنشورات والفيديو المفرد تُحسب ضمن الحد اليومي فقط.
- التعليقات: حتى 25 في النداء لريديت، و20 لتيك توك ويوتيوب. البحث: حتى 20 تيك توك، 25 ريديت، 10 يوتيوب.
- عند بلوغ حد تتوقف الأداة برسالة واضحة (أو تنتظر مع `--wait`). عند 429 تحترم `Retry-After`.
- العدّاد محلي؛ إذا استخدمت المفتاح من أداة أخرى فقد يختلف عن عدّاد البوابة.
- بحث ريديت يطابق المنشورات التي تحتوي **كل** الكلمات، لذلك تختصر الأداة استعلامات ريديت إلى 2–3 كلمات.

## قواعد الاشتباك

1. لا استدعاء بدون سؤال محدد مسبقًا.
2. النتيجة الفارغة لا تُحتسب: وسّع الاستعلام بدل تكراره.
3. لا تسحب ما لا تعرف أين تخزنه.
4. أي رقم يذهب للعميل يمر على عين بشرية.

## الاختبارات

```bash
python3 -m unittest discover -s tests -v
```

كلها تعمل بدون شبكة وبمفتاح وهمي (HTTP مُحاكى).

## إخلاء مسؤولية

freeapi.so / Monid بوابة **غير رسمية** وليست الواجهة الرسمية لتيك توك أو ريديت أو يوتيوب. أنت مسؤول عن الالتزام بشروط استخدام هذه المنصات وشروط Monid، وعن تحمّل استقرار البوابة وتغيّر مساراتها أو بارامتراتها. الأداة للقراءة فقط ولا تنشر ولا تسجّل الدخول إلى أي حساب. هذه أداة growth hacking / بحث تسويقي وليست أداة اختبار اختراق.

## الترخيص

MIT — انظر [LICENSE](LICENSE).

---

## English

## Landing page

The project page lives at `https://androidlabar.github.io/pirate-recon/`. To enable it: **Settings → Pages → Deploy from a branch → main → /docs → Save**. It is a single `docs/index.html` with no build step, and picks Arabic, English or Simplified Chinese from the browser language or from what you type into its terminal.

**pirate-recon** is a stdlib-only Python CLI for social-media marketing research over the freeapi.so gateway (Monid, provider `sft`): competitor hooks from transcripts, Reddit voice-of-customer and objections, influencer vetting, and mention/trend tracking across TikTok, Reddit and YouTube with one key.

```bash
export MONID_KEY=...            # from https://app.monid.ai
python3 pirate.py plan
python3 pirate.py recon "meal prep" --top 20
python3 pirate.py hooks "meal prep" --top 8
python3 pirate.py matrix
python3 pirate.py objections "meal prep"
python3 pirate.py gap "meal prep"
python3 pirate.py vet --handle someone --plat tiktok
python3 pirate.py poach "competitor"
python3 pirate.py mentions "brand" && python3 pirate.py diff "brand"
python3 pirate.py export --what hooks --format csv > hooks.csv
```

Generic commands expose all 17 endpoints: `search`, `profile`, `posts`, `post`, `comments`, `transcript` (each takes a platform), plus `raw <endpoint> --param k=v` and `endpoints`.

Calls are `POST https://api.monid.ai/v1/run` with `{"provider":"sft","endpoint":"/free/...","maxCost":0,"input":{"body":{...}}}`. Responses are cached in SQLite (transcripts 24h). Limits enforced locally: 50/hour, 200/day, reset at 00:00 UTC, empty/404 results not counted, daily category budget 120 search / 40 transcript / 40 comments. `DEBUG=1` dumps raw requests/responses; `PIRATE_PARAM_MAP` renames wire parameters without code changes.

Disclaimer: freeapi.so is an unofficial gateway, not the platforms' official API. You are responsible for complying with the platforms' and Monid's terms and for the gateway's stability.
