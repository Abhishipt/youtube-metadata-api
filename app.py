import os
import re
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "https://tools.techsubidha.com",
                "https://www.tools.techsubidha.com",
            ]
        }
    },
)

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY")

# Standard YouTube Category ID to Name mapping (avoids extra API calls)
CATEGORY_MAP = {
    "1": "Film & Animation",
    "2": "Autos & Vehicles",
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "18": "Short Movies",
    "19": "Travel & Events",
    "20": "Gaming",
    "21": "Videoblogging",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology",
    "29": "Nonprofits & Activism",
    "30": "Movies",
    "31": "Anime/Animation",
    "32": "Action/Adventure",
    "33": "Classics",
    "34": "Comedy",
    "35": "Documentary",
    "36": "Drama",
    "37": "Family",
    "38": "Foreign",
    "39": "Horror",
    "40": "Sci-Fi/Fantasy",
    "41": "Thriller",
    "42": "Shorts",
    "43": "Shows",
    "44": "Trailers",
}


def extract_video_id(url):
    """Extract the 11-character YouTube video ID from any YouTube URL format."""
    pattern = r"(?:v=|\/shorts\/|\/embed\/|\/live\/|youtu\.be\/)([0-9A-Za-z_-]{11})"
    match = re.search(pattern, url)
    return match.group(1) if match else None


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "YouTube Metadata API is running ✅"}), 200


@app.route("/ping", methods=["GET"])
def ping():
    return "pong", 200


@app.route("/extract", methods=["POST"])
def extract_metadata():
    if not YOUTUBE_API_KEY:
        return jsonify({"error": "Server API key is not configured."}), 500

    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "Please provide a YouTube URL."}), 400

    video_id = extract_video_id(url)
    if not video_id:
        return jsonify({"error": "Invalid YouTube URL. Please check the link."}), 400

    try:
        api_url = "https://www.googleapis.com/youtube/v3/videos"
        params = {
            "part": "snippet,statistics",
            "id": video_id,
            "key": YOUTUBE_API_KEY,
        }
        res = requests.get(api_url, params=params, timeout=15)
        payload = res.json()

        if res.status_code != 200:
            err_msg = payload.get("error", {}).get("message", "YouTube API request failed.")
            return jsonify({"error": err_msg}), res.status_code

        items = payload.get("items", [])
        if not items:
            return jsonify({"error": "Video not found, private, or removed."}), 404

        snippet = items[0].get("snippet", {})
        stats = items[0].get("statistics", {})

        cat_id = str(snippet.get("categoryId", ""))
        cat_name = CATEGORY_MAP.get(cat_id, "Uncategorized")
        views_raw = stats.get("viewCount")

        return jsonify({
            "title": snippet.get("title", "N/A"),
            "channel": snippet.get("channelTitle", "N/A"),
            "views": int(views_raw) if views_raw is not None else 0,
            "categories": [cat_name],
            "tags": snippet.get("tags", []),
            "description": snippet.get("description", ""),
        }), 200

    except requests.Timeout:
        return jsonify({"error": "Request to YouTube timed out. Please try again."}), 504
    except Exception as e:
        return jsonify({"error": f"Extraction failed: {str(e)}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)