import time
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from ytmusicapi import YTMusic

app = FastAPI()
ytmusic = YTMusic()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://sonixweb.netlify.app", "http://localhost:5500", "*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

CACHE = {}
CACHE_TTL = 15 * 60  # 15 minutes


@app.get("/")
def health_check():
    return {"status": "ok", "service": "sonix-ytmusic-api"}


@app.get("/search")
def search_songs(query: str = Query(..., min_length=2), limit: int = 15):
    cache_key = f"{query.lower().strip()}:{limit}"
    now = time.time()

    if cache_key in CACHE:
        ts, cached_data = CACHE[cache_key]
        if now - ts < CACHE_TTL:
            return {"result": cached_data}

    raw_results = ytmusic.search(query, filter="songs", limit=limit)
    songs = []

    for item in raw_results:
        video_id = item.get("videoId")
        if not video_id:
            continue

        thumbnails = item.get("thumbnails") or []
        cover = thumbnails[-1]["url"] if thumbnails else ""
        artists = ", ".join(a["name"] for a in item.get("artists", []) if a.get("name"))

        songs.append({
            "id": video_id,
            "title": item.get("title", "Unknown Title"),
            "artist": artists or "Unknown Artist",
            "cover": cover,
            "duration": item.get("duration_seconds", 0),
            "category": (item.get("album") or {}).get("name", ""),
        })

    CACHE[cache_key] = (now, songs)
    return {"result": songs}
