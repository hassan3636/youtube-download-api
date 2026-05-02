from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp
import re

app = FastAPI(title="YouTube Download API")

# السماح لتطبيق Flutter بالوصول
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# =============================
# Helper Functions
# =============================

def extract_video_id(video_id_or_url: str) -> str:
    """يقبل video_id مباشرة أو رابط يوتيوب كامل"""
    patterns = [
        r"(?:v=|youtu\.be/|embed/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, video_id_or_url)
        if match:
            return match.group(1)
    # لو مش رابط، يعني هو video_id مباشرة
    if re.match(r'^[a-zA-Z0-9_-]{11}$', video_id_or_url):
        return video_id_or_url
    raise HTTPException(status_code=400, detail="video_id غير صحيح")


def get_size_mb(filesize: int | None) -> float | None:
    if filesize:
        return round(filesize / (1024 * 1024), 1)
    return None


# =============================
# Endpoints
# =============================

@app.get("/")
def root():
    return {"status": "Server is running ✅", "version": "1.0.0"}


@app.get("/qualities")
def get_qualities(video_id: str = Query(..., description="YouTube video ID أو رابط كامل")):
    """
    يرجع الجودات المتاحة للفيديو مع حجم كل جودة
    """
    vid = extract_video_id(video_id)
    url = f"https://www.youtube.com/watch?v={vid}"

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"تعذر جلب معلومات الفيديو: {str(e)}")

    formats = info.get("formats", [])

    # نفلتر على الفورمات اللي فيها فيديو + صوت معاً (muxed)
    # أو نجمع video + audio لو مفيش muxed بجودة عالية
    quality_map = {}

    PREFERRED_ITAGS = {
        18:  {"label": "360p",  "note": ""},
        22:  {"label": "720p",  "note": "HD"},
        137: {"label": "1080p", "note": "FHD"},
        136: {"label": "720p",  "note": "HD"},
        135: {"label": "480p",  "note": ""},
        134: {"label": "360p",  "note": ""},
        133: {"label": "240p",  "note": ""},
    }

    for f in formats:
        itag = f.get("format_id")
        try:
            itag_int = int(itag)
        except (ValueError, TypeError):
            continue

        if itag_int not in PREFERRED_ITAGS:
            continue

        # يتجاهل لو مفيش audio (إلا 137 و 136 و 135 بنتعامل معاها لو مفيش بديل)
        acodec = f.get("acodec", "none")
        vcodec = f.get("vcodec", "none")
        if vcodec == "none":
            continue

        label = PREFERRED_ITAGS[itag_int]["label"]
        note  = PREFERRED_ITAGS[itag_int]["note"]
        size  = get_size_mb(f.get("filesize") or f.get("filesize_approx"))
        has_audio = acodec != "none"

        # نحتفظ بأفضل خيار لكل جودة
        if label not in quality_map:
            quality_map[label] = {
                "label": label,
                "note": note,
                "itag": itag_int,
                "size_mb": size,
                "has_audio": has_audio,
            }
        else:
            # نفضل اللي عنده صوت
            if has_audio and not quality_map[label]["has_audio"]:
                quality_map[label] = {
                    "label": label,
                    "note": note,
                    "itag": itag_int,
                    "size_mb": size,
                    "has_audio": has_audio,
                }

    # ترتيب من الأعلى للأقل جودة
    order = ["1080p", "720p", "480p", "360p", "240p"]
    qualities = [quality_map[q] for q in order if q in quality_map]

    if not qualities:
        raise HTTPException(status_code=404, detail="لا توجد جودات متاحة لهذا الفيديو")

    return {
        "video_id": vid,
        "title": info.get("title", ""),
        "thumbnail": info.get("thumbnail", ""),
        "duration_seconds": info.get("duration", 0),
        "qualities": qualities,
    }


@app.get("/download")
def get_download_url(
    video_id: str = Query(..., description="YouTube video ID أو رابط كامل"),
    itag: int = Query(..., description="رقم الـ itag المختار من /qualities"),
):
    """
    يرجع رابط التحميل المباشر للجودة المطلوبة
    """
    vid = extract_video_id(video_id)
    url = f"https://www.youtube.com/watch?v={vid}"

    # لو الـ itag مش عنده audio (مثلاً 137) → نضيف audio تلقائياً
    VIDEO_ONLY_ITAGS = {137, 136, 135, 134, 133}

    if itag in VIDEO_ONLY_ITAGS:
        # نجمع video + audio (bestaudio)
        format_selector = f"{itag}+bestaudio[ext=m4a]/best[height<={_itag_to_height(itag)}]"
    else:
        format_selector = str(itag)

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "format": format_selector,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"تعذر جلب رابط التحميل: {str(e)}")

    # لو فيه requested_formats (video + audio منفصلين) → نرجع كلاهما
    requested = info.get("requested_formats")
    if requested and len(requested) == 2:
        video_fmt = next((f for f in requested if f.get("vcodec") != "none"), None)
        audio_fmt = next((f for f in requested if f.get("acodec") != "none" and f.get("vcodec") == "none"), None)

        # لو الفيديو والأوديو منفصلين، Flutter محتاج يدمجهم
        # بس ده صعب في Flutter، فنرجع أحسن muxed format بديل
        return _fallback_muxed(vid, url, info)

    download_url = info.get("url")
    if not download_url:
        raise HTTPException(status_code=404, detail="لم يتم العثور على رابط التحميل")

    size = get_size_mb(info.get("filesize") or info.get("filesize_approx"))
    height = info.get("height", 0)
    quality_label = f"{height}p" if height else "unknown"

    return {
        "video_id": vid,
        "title": info.get("title", ""),
        "quality": quality_label,
        "size_mb": size,
        "ext": info.get("ext", "mp4"),
        "url": download_url,
    }


def _itag_to_height(itag: int) -> int:
    mapping = {137: 1080, 136: 720, 135: 480, 134: 360, 133: 240}
    return mapping.get(itag, 720)


def _fallback_muxed(vid: str, url: str, original_info: dict):
    """
    لو الجودة المطلوبة مش متاحة كـ muxed،
    نرجع أحسن muxed format متاح
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "format": "best[ext=mp4]/best",
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    download_url = info.get("url")
    if not download_url:
        raise HTTPException(status_code=404, detail="لم يتم العثور على رابط التحميل")

    size = get_size_mb(info.get("filesize") or info.get("filesize_approx"))
    height = info.get("height", 0)

    return {
        "video_id": vid,
        "title": info.get("title", ""),
        "quality": f"{height}p",
        "size_mb": size,
        "ext": info.get("ext", "mp4"),
        "url": download_url,
        "note": "تم اختيار أقرب جودة متاحة",
    }
