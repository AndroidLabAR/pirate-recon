# PirateRecon v1.1.0 — صفحة المشروع

## الجديد

- صفحة مشروع ثلاثية اللغة (العربية والإنجليزية والصينية المبسطة) في `docs/index.html`، تُنشر عبر GitHub Pages من مجلد `/docs` دون خطوة بناء: https://androidlabar.github.io/pirate-recon/
- بانر المشروع `docs/banner.svg` في أعلى README.
- تحسينات صياغة عربية في مخرجات الأداة.
- تقدير أمر `plan` يعرض عدد الـtranscripts حسب `--top` بدل رقم ثابت.
- README باللغات الثلاث مع روابط متبادلة وقسم تشغيل على Android وTermux.

## English

- Trilingual project page (Arabic, English, Simplified Chinese) in `docs/index.html`, published via GitHub Pages from `/docs` with no build step: https://androidlabar.github.io/pirate-recon/
- Project banner in the README, improved Arabic wording in tool output, and `plan` estimates that follow `--top`.

## 简体中文

- 三语项目主页（阿拉伯语、英语、简体中文）位于 `docs/index.html`，通过 GitHub Pages 从 `/docs` 发布，无需构建：https://androidlabar.github.io/pirate-recon/
- README 新增项目横幅，工具输出的阿拉伯语表述优化，`plan` 预估随 `--top` 变化。

## التحقق

- 21 اختبار وحدة ناجحًا دون شبكة وبمفتاح وهمي.
- `--version` يعرض `pirate-recon 1.1.0`، و`plan` يعمل دون مفتاح.
- لم يُختبر الاتصال الفعلي بخدمة Monid بمفتاح حقيقي ولا التشغيل على جهاز Termux فعلي بعد.
