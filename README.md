# YouTube Download API 🎬

سيرفر Python بيجيب روابط تحميل فيديوهات يوتيوب بجودات مختلفة.

---

## الـ Endpoints

### `GET /`
تأكد إن السيرفر شغال.

### `GET /qualities?video_id=VIDEO_ID`
يرجع الجودات المتاحة للفيديو.

**مثال:**
```
GET /qualities?video_id=dQw4w9WgXcQ
```

**الرد:**
```json
{
  "video_id": "dQw4w9WgXcQ",
  "title": "اسم الفيديو",
  "thumbnail": "https://...",
  "duration_seconds": 212,
  "qualities": [
    { "label": "720p", "note": "HD", "itag": 22, "size_mb": 45.2, "has_audio": true },
    { "label": "360p", "note": "",   "itag": 18, "size_mb": 18.1, "has_audio": true }
  ]
}
```

### `GET /download?video_id=VIDEO_ID&itag=ITAG`
يرجع رابط التحميل المباشر.

**مثال:**
```
GET /download?video_id=dQw4w9WgXcQ&itag=22
```

**الرد:**
```json
{
  "video_id": "dQw4w9WgXcQ",
  "title": "اسم الفيديو",
  "quality": "720p",
  "size_mb": 45.2,
  "ext": "mp4",
  "url": "https://rr1---sn-xxx.googlevideo.com/..."
}
```

---

## رفع على Render

1. ارفع الملفات على GitHub repo جديد
2. اذهب إلى [render.com](https://render.com) وسجل دخول
3. اضغط **New → Web Service**
4. اختار الـ repo
5. Render هيقرأ `render.yaml` تلقائياً ✅
6. اضغط **Deploy**

---

## ملاحظة مهمة ⚠️

- الـ URL اللي بيرجعه السيرفر **مؤقت** (بتنتهي في ~6 ساعات)
- Flutter لازم يطلب URL جديد كل ما الطالب يضغط تحميل
- السيرفر بينام بعد 15 دقيقة خمول على الـ free plan
