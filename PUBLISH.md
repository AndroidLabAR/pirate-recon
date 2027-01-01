# حزمة نشر pirate-recon

## اسم المستودع المقترح

`pirate-recon` تحت حساب GitHub ‏`AndroidLabAR`:
https://github.com/AndroidLabAR/pirate-recon

## وصف المستودع (Description)

أداة Python لأبحاث التسويق على TikTok وReddit وYouTube: hooks المنافسين واعتراضات العملاء وفرز المؤثرين | Python CLI for social-media marketing research: competitor hooks, Reddit objections, influencer vetting

## Topics مقترحة

`python` · `cli` · `tiktok` · `reddit` · `youtube` · `marketing-research` · `social-media` · `competitor-analysis` · `growth-hacking` · `termux` · `android` · `monid`

## قبل الرفع

- تأكد أن `.env` و`pirate.db` غير موجودين في الحزمة (موجودان في `.gitignore`).
- لا تضع مفتاح `MONID_KEY` الحقيقي في أي ملف؛ المفتاح من متغير بيئة أو `.env` محلي فقط.
- حدّث `<رابط-المستودع>` في README برابط المستودع الفعلي بعد إنشائه.
- جرّب أول اتصال فعلي بمفتاحك على أمر خفيف مثل `python3 pirate.py plan` ثم بحث صغير، وراقب أي HTTP 400 لتصحيح أسماء البارامترات المفترضة عبر `PIRATE_PARAM_MAP`.

## أوامر الرفع (بعد إنشاء مستودع فارغ على GitHub)

```bash
cd pirate-recon
git init
git add .
git commit -m "pirate-recon v1.0.0"
git branch -M main
git remote add origin https://github.com/AndroidLabAR/pirate-recon.git
git push -u origin main
```

## تغريدة الإطلاق (@AndroidLabAR)

التغريدة الرئيسية (بدون رابط وبدون هاشتاق وبدون إيموجي):

تبغى تعرف وش يخلي فيديوهات منافسينك تنتشر ووش يعترض عليه عملاؤك قبل ما يشتروا؟ أداة pirate-recon تشتغل من جوالك على Termux وتفكك hooks المنافسين من TikTok وYouTube وتطلع اعتراضات العملاء من Reddit وتفرز المؤثرين قبل التعاقد، وكلها Python بدون مكتبات خارجية وبمفتاح Monid واحد، بس انتبه إنها أداة عينات للقراءة فقط ومو API رسمية من المنصات.

أول رد (الرابط):

رابط المشروع: https://github.com/AndroidLabAR/pirate-recon
