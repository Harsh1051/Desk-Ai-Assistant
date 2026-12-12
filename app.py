import os
import sys
from urllib.parse import urlparse
from flask import Flask, render_template, request, jsonify, send_from_directory, Response, send_file
from assistant_core import assistant_instance, SONGS_DIR, NEURAL_VOICES, is_online
from services.gemini_router import gemini_router
from config.settings import update_gemini_model, GEMINI_MODEL

app = Flask(__name__, static_folder="static", template_folder="templates")


@app.route("/")
def index():
    resp = Response(render_template("index.html"), mimetype="text/html")
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp


@app.route("/favicon.ico")
def favicon():
    return Response(status=204)


@app.route("/healthz", methods=["GET"])
def healthz():
    """Lightweight health check endpoint for Render and cloud load balancers."""
    return jsonify({"status": "ok"}), 200




@app.route("/sw.js")
def service_worker():
    """Serves the Service Worker for offline web caching and PWA functionality."""
    sw_path = os.path.join(app.static_folder, "sw.js")
    resp = send_file(sw_path, mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/api/network-status", methods=["GET"])
def network_status():
    """Returns live network connectivity and offline resilience state."""
    online = is_online()
    return jsonify({
        "success": True,
        "online": online,
        "mode": "ONLINE_HYBRID" if online else "OFFLINE_LOCAL_CORE",
        "capabilities": {
            "offline_music": True,
            "offline_voice_tts": True,
            "offline_app_launch": True,
            "offline_system_control": True,
            "offline_math_knowledge": True
        }
    })


@app.route("/api/model", methods=["GET", "POST"])
def manage_model():
    """Returns active model details or dynamically switches the active LLM."""
    if request.method == "POST":
        data = request.get_json(force=True, silent=True) or {}
        new_model = data.get("model", "").strip()
        if not new_model:
            return jsonify({"success": False, "error": "Model name is required."}), 400

        # Update in gemini_router and in settings / .env
        gemini_router.set_model(new_model)
        update_gemini_model(new_model)

        return jsonify({
            "success": True,
            "current_model": gemini_router.get_model(),
            "message": f"AI language model successfully switched to {gemini_router.get_model()}"
        })

    return jsonify({
        "success": True,
        "current_model": gemini_router.get_model(),
        "models": gemini_router.list_available_models(),
        "is_available": gemini_router.is_available()
    })


@app.route("/api/voices", methods=["GET"])
def get_voices():
    return jsonify({"success": True, "voices": NEURAL_VOICES})



import threading
from collections import OrderedDict

# In-memory LRU cache for synthesized TTS audio chunks
_tts_cache = OrderedDict()
_tts_cache_lock = threading.Lock()
_MAX_TTS_CACHE_SIZE = 300


@app.route("/api/tts/neural", methods=["GET", "POST"])
def tts_neural():
    if request.method == "POST":
        data = request.get_json(force=True, silent=True) or {}
    else:
        data = request.args.to_dict()

    text = data.get("text", "").strip()
    voice = data.get("voice", "en-US-ChristopherNeural")
    try:
        rate = float(data.get("rate", 0))
    except (ValueError, TypeError):
        rate = 0.0
    try:
        pitch = float(data.get("pitch", 0))
    except (ValueError, TypeError):
        pitch = 0.0

    if not text:
        return jsonify({"success": False, "error": "Text is required."}), 400

    import re
    clean_text = re.sub(r'https?://\S+', '', text)
    clean_text = re.sub(r'[*_~`#]', '', clean_text).strip()
    if not clean_text:
        clean_text = "Ready."

    voice_id = NEURAL_VOICES.get(voice, {}).get("id", voice) if voice in NEURAL_VOICES else voice
    rate_str = f"{int(rate):+d}%"
    pitch_str = f"{int(pitch):+d}Hz"
    cache_key = (clean_text, voice_id, rate_str, pitch_str)

    # Check cache first for instant 0ms response
    with _tts_cache_lock:
        if cache_key in _tts_cache:
            _tts_cache.move_to_end(cache_key)
            audio_bytes = _tts_cache[cache_key]
            return Response(
                audio_bytes,
                mimetype="audio/mpeg",
                headers={
                    "Accept-Ranges": "bytes",
                    "Cache-Control": "public, max-age=86400",
                    "Content-Disposition": "inline",
                    "X-TTS-Cache": "HIT"
                }
            )

    import edge_tts
    import asyncio

    async def _fetch():
        comm = edge_tts.Communicate(clean_text, voice_id, rate=rate_str, pitch=pitch_str)
        buf = bytearray()
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
        return bytes(buf)

    try:
        audio_data = asyncio.run(_fetch())
        if audio_data:
            with _tts_cache_lock:
                if len(_tts_cache) >= _MAX_TTS_CACHE_SIZE:
                    _tts_cache.popitem(last=False)
                _tts_cache[cache_key] = audio_data

        return Response(
            audio_data,
            mimetype="audio/mpeg",
            headers={
                "Accept-Ranges": "bytes",
                "Cache-Control": "public, max-age=86400",
                "Content-Disposition": "inline",
                "X-TTS-Cache": "MISS"
            }
        )
    except Exception as e:
        print(f"[app] TTS generation warning (offline fallback triggered): {e}")
        return jsonify({"success": False, "offline": True, "error": str(e)}), 503



@app.route("/api/command", methods=["POST"])
def handle_command():
    data = request.get_json(force=True, silent=True) or {}
    query = data.get("query", "").strip()
    persona = data.get("persona", "male")
    lang = data.get("lang", "en")
    if not query:
        return jsonify({"success": False, "error": "Query cannot be empty."}), 400
    
    result = assistant_instance.execute_command(query, persona=persona, lang=lang, skip_tts=True)
    return jsonify(result)


@app.route("/api/speech/listen", methods=["GET"])
def speech_listen():
    # Capture audio from backend mic
    listen_result = assistant_instance.listen_microphone()
    if not listen_result.get("success"):
        return jsonify(listen_result), 200
    
    query = listen_result.get("query")
    # Auto-execute command
    exec_result = assistant_instance.execute_command(query)
    return jsonify(exec_result)


@app.route("/api/speak", methods=["POST"])
def handle_speak():
    data = request.get_json(force=True, silent=True) or {}
    text = data.get("text", "")
    assistant_instance.speak(text)
    return jsonify({"success": True, "spoken": text})


@app.route("/api/voice-toggle", methods=["POST"])
def toggle_voice():
    data = request.get_json(force=True, silent=True) or {}
    enable = data.get("enable")
    if enable is not None:
        assistant_instance.voice_enabled = bool(enable)
    else:
        assistant_instance.voice_enabled = not assistant_instance.voice_enabled
    return jsonify({"success": True, "voice_enabled": assistant_instance.voice_enabled})


@app.route("/api/system-stats", methods=["GET"])
def system_stats():
    telemetry = assistant_instance.get_system_telemetry()
    return jsonify(telemetry)


@app.route("/api/music/list", methods=["GET"])
def list_music():
    songs = assistant_instance.get_songs_list()
    return jsonify({"success": True, "songs": songs})


@app.route("/api/music/search-and-play", methods=["POST"])
def search_and_play_music():
    data = request.get_json(force=True, silent=True) or {}
    query = data.get("query", "").strip()
    if not query:
        return jsonify({"success": False, "error": "Song query cannot be empty."}), 400
    
    result = assistant_instance.search_and_stream_music(query)
    return jsonify(result)


@app.route("/api/music/search-multi", methods=["POST"])
def search_multi_music():
    data = request.get_json(force=True, silent=True) or {}
    query = data.get("query", "").strip()
    count = int(data.get("count", 5))
    if not query:
        return jsonify({"success": False, "error": "Song query cannot be empty."}), 400
    
    results = assistant_instance.search_multiple_songs(query, count=count)
    return jsonify({"success": True, "results": results})


@app.route("/api/music/taste/record", methods=["POST", "GET"], strict_slashes=False)
def record_music_taste():
    if request.method == "GET":
        data = request.args.to_dict()
    else:
        data = request.get_json(force=True, silent=True) or {}
    title = data.get("title", "")
    artist = data.get("artist", "")
    query = data.get("query", "")
    
    taste = assistant_instance.memory_learner.record_music_taste(title, artist, query)
    return jsonify({"success": True, "taste": taste})


@app.route("/api/music/taste/profile", methods=["GET"], strict_slashes=False)
def get_music_taste_profile():
    summary = assistant_instance.memory_learner.get_music_taste_summary()
    return jsonify({"success": True, "profile": summary})


@app.route("/api/music/recommendations", methods=["GET"], strict_slashes=False)
def get_music_recommendations():
    recommendation_queries = assistant_instance.memory_learner.generate_taste_recommendations(count=6)
    return jsonify({"success": True, "recommendations": recommendation_queries})


@app.route("/api/music/next-recommendation", methods=["POST", "GET"], strict_slashes=False)
def get_next_music_recommendation():
    if request.method == "GET":
        data = request.args.to_dict()
    else:
        data = request.get_json(force=True, silent=True) or {}
    current_title = data.get("current_title")
    current_artist = data.get("current_artist")
    history = data.get("history", [])
    if isinstance(history, str):
        history = [h.strip() for h in history.split(",") if h.strip()]

    try:
        track = assistant_instance.get_next_recommended_track(current_title, current_artist, history)
    except Exception as exc:
        # Provider rejection is an availability issue, not an application crash.
        app.logger.warning("Next music recommendation unavailable: %s", exc)
        track = {"success": False, "error": "Music recommendation is temporarily unavailable."}

    if track and track.get("success"):
        return jsonify(track)
    # A provider failure or empty local library is a valid autoplay result.
    return jsonify({
        "success": False,
        "error": (track or {}).get("error", "No next track is available.")
    })


@app.route("/api/music/play", methods=["POST"])
def play_music():
    data = request.get_json(force=True, silent=True) or {}
    song_name = data.get("song")
    result = assistant_instance.play_song(song_name)
    return jsonify(result)


@app.route("/api/music/proxy", methods=["GET"])
def proxy_music_stream():
    """Proxy a verified YouTube or cloud audio stream with HTML5 range support."""
    import requests

    target_url = request.args.get("url", "")
    if not target_url:
        return "Missing stream URL", 400

    # Only proxy verified music CDNs to prevent an open proxy.
    parsed_url = urlparse(target_url)
    host = (parsed_url.hostname or "").lower()
    allowed_hosts = (
        ".googlevideo.com",
        ".sndcdn.com",
        ".soundcloud.com",
        ".saavncdn.com",
        ".saavn.com"
    )
    if parsed_url.scheme != "https" or not any(host.endswith(h) for h in allowed_hosts):
        return "Unsupported music stream host", 400

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Encoding': 'identity',
        'Accept': '*/*',
    }
    if host.endswith(".googlevideo.com"):
        headers['User-Agent'] = 'com.google.android.youtube/19.09.37 (Linux; U; Android 11) gzip'

    range_header = request.headers.get('Range')
    if range_header:
        headers['Range'] = range_header

    try:
        req = requests.get(target_url, headers=headers, stream=True, timeout=(5, 30))
        if req.status_code not in (200, 206):
            app.logger.warning("Music CDN rejected stream with HTTP %s", req.status_code)
            req.close()
            return jsonify({"success": False, "error": "The music provider rejected or expired this stream. Please try the track again."}), 502

        content_type = req.headers.get('Content-Type')
        if not content_type or 'text' in content_type:
            if '.mp3' in target_url:
                content_type = 'audio/mpeg'
            else:
                content_type = 'audio/mp4'

        response_headers = {
            "Accept-Ranges": req.headers.get("Accept-Ranges", "bytes"),
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-store",
        }
        for header in ("Content-Length", "Content-Range"):
            if req.headers.get(header):
                response_headers[header] = req.headers[header]

        return Response(req.iter_content(chunk_size=65536), status=req.status_code, headers=response_headers, content_type=content_type)
    except requests.RequestException as exc:
        app.logger.warning("Music stream proxy request failed: %s", exc)
        return jsonify({"success": False, "error": "Music stream connection failed. Please try again."}), 502

@app.route("/songs/<path:filename>")
def stream_song(filename):
    return send_from_directory(SONGS_DIR, filename)


@app.route("/api/email/send", methods=["POST"])
def send_email():
    data = request.get_json(force=True, silent=True) or {}
    to_email = data.get("to")
    subject = data.get("subject", "Jarvis Assistant Message")
    content = data.get("content", "")
    smtp_user = data.get("smtp_user")
    smtp_pass = data.get("smtp_pass")

    if not to_email or not content:
        return jsonify({"success": False, "error": "Recipient email and content are required."}), 400

    res = assistant_instance.send_email(to_email, subject, content, smtp_user, smtp_pass)
    return jsonify(res)


@app.route("/api/memory/stats", methods=["GET"])
def memory_stats():
    """Returns neural memory statistics and auto-learned counts."""
    stats = assistant_instance.memory_learner.get_memory_stats()
    return jsonify({"success": True, "stats": stats})


@app.route("/api/memory/clear", methods=["POST"])
def clear_memory():
    """Clears neural memory cache."""
    assistant_instance.memory_learner.memory["learned_knowledge"] = {}
    assistant_instance.memory_learner.memory["memory_stats"]["total_learned"] = 0
    assistant_instance.memory_learner.save_memory()
    return jsonify({"success": True, "message": "Neural memory cache successfully purged."})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[Jarvis HUD] Starting Web Assistant on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)

