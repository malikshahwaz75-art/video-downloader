from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from urllib.parse import urlparse
import yt_dlp, os, glob, shutil, tempfile

app = Flask(__name__)
CORS(app, expose_headers=["Content-Disposition"])
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SUPPORTED_HOSTS = ("youtube.com", "youtu.be", "facebook.com", "fb.watch", "fb.com", "tiktok.com")

def is_supported_url(url):
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname.lower().rstrip(".")
        return any(host == d or host.endswith("." + d) for d in SUPPORTED_HOSTS)
    except (TypeError, ValueError):
        return False

@app.route("/")
def index():
    return send_file(os.path.join(BASE_DIR, "index.html"))

@app.route("/health")
def health():
    return jsonify(status="ok", ffmpeg=bool(shutil.which("ffmpeg")), yt_dlp_version=yt_dlp.version.__version__)

@app.route("/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = data.get("mode", "video")
    quality = str(data.get("quality", "best"))
    if not url:
        return jsonify(error="URL is required."), 400
    if not is_supported_url(url):
        return jsonify(error="Only valid YouTube, Facebook and TikTok URLs are supported."), 400
    if mode not in ("video", "audio") or quality not in ("best", "1080", "720", "480"):
        return jsonify(error="Invalid download type or quality."), 400

    tmp_dir = tempfile.mkdtemp(prefix="dl_")
    has_ffmpeg = bool(shutil.which("ffmpeg"))
    base_opts = {
        "outtmpl": os.path.join(tmp_dir, "%(title).80s.%(ext)s"),
        "noplaylist": True, "quiet": True, "no_warnings": True,
        "restrictfilenames": True, "retries": 3, "fragment_retries": 3,
        "socket_timeout": 45,
        "http_headers": {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"}
    }
    if mode == "audio":
        if not has_ffmpeg:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return jsonify(error="FFmpeg is required on the server for MP3 conversion."), 503
        opts = {**base_opts, "format": "bestaudio/best", "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]}
        ext = "mp3"
    else:
        if quality in ("1080", "720", "480"):
            if has_ffmpeg:
                fmt = f"bestvideo[height<={quality}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={quality}]+bestaudio/best[height<={quality}][ext=mp4]/best[height<={quality}]/best"
            else:
                fmt = f"best[height<={quality}][ext=mp4]/best[height<={quality}]/best"
        else:
            fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best[ext=mp4]/best" if has_ffmpeg else "best[ext=mp4]/best"
        opts = {**base_opts, "format": fmt}
        if has_ffmpeg:
            opts["merge_output_format"] = "mp4"
        ext = "mp4"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
        found = glob.glob(os.path.join(tmp_dir, f"*.{ext}"))
        if not found:
            found = [p for p in glob.glob(os.path.join(tmp_dir, "*")) if os.path.isfile(p)]
        if not found:
            raise RuntimeError("Download finished but no output file was found.")
        path = max(found, key=os.path.getsize)
        filename = secure_filename(os.path.basename(path)) or ("audio.mp3" if mode == "audio" else "video.mp4")
        response = send_file(path, as_attachment=True, download_name=filename)
        response.call_on_close(lambda: shutil.rmtree(tmp_dir, ignore_errors=True))
        return response
    except Exception as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        app.logger.exception("Download failed")
        msg = str(exc)
        return jsonify(error=msg[:500] or "Download failed."), 502

@app.errorhandler(413)
def too_large(_error):
    return jsonify(error="Request is too large."), 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
