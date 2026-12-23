"""Resumable upload, thumbnail, and lookup of an already-uploaded episode."""
import time
from pathlib import Path

import requests

from .metadata import request_body

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"


class UploadError(RuntimeError):
    pass


def _reason(response):
    try:
        error = response.json()["error"]
        return f"{response.status_code} {error['errors'][0]['reason']}: {error['message']}"[:300]
    except (ValueError, KeyError, IndexError, TypeError):
        return f"HTTP {response.status_code}"


class YouTube:
    def __init__(self, token, settings, session=None, sleep=time.sleep, retries=4):
        self.auth = {"Authorization": f"Bearer {token}"}
        self.settings, self.sleep, self.retries = settings, sleep, retries
        self.session = session or requests.Session()

    def upload(self, video_path, meta, notify=True):
        data = Path(video_path).read_bytes()
        size = len(data)
        start = self.session.post(
            f"{UPLOAD}/videos", timeout=60,
            params={"uploadType": "resumable", "part": "snippet,status,paidProductPlacementDetails",
                    "notifySubscribers": str(notify).lower()},
            headers={**self.auth, "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
            json=request_body(meta, self.settings))
        if start.status_code != 200:
            raise UploadError("رفض YouTube بدء الرفع: " + _reason(start))
        url, offset = start.headers["Location"], 0
        for attempt in range(1, self.retries + 1):
            try:
                response = self.session.put(url, data=data[offset:], timeout=600, headers={
                    **self.auth, "Content-Range": f"bytes {offset}-{size - 1}/{size}"})
                if response.status_code in (200, 201):
                    return self._video_id(response)
                if response.status_code not in (308, 500, 502, 503, 504):
                    raise UploadError("فشل الرفع: " + _reason(response))
            except requests.RequestException:
                pass
            self.sleep(2 ** attempt)
            try:  # ask how much arrived before resending
                status = self.session.put(url, timeout=60, headers={**self.auth, "Content-Range": f"bytes */{size}"})
            except requests.RequestException:
                continue
            if status.status_code in (200, 201):
                return self._video_id(status)
            received = status.headers.get("Range")
            offset = int(received.rsplit("-", 1)[1]) + 1 if received else 0
        raise UploadError("فشل الرفع بعد عدة محاولات")

    @staticmethod
    def _video_id(response):
        video_id = response.json().get("id")
        if not video_id:
            raise UploadError("لم يُرجع YouTube معرف الفيديو")
        return video_id

    def set_thumbnail(self, video_id, path):
        response = self.session.post(f"{UPLOAD}/thumbnails/set", timeout=120, params={"videoId": video_id},
                                     headers={**self.auth, "Content-Type": "image/jpeg"},
                                     data=Path(path).read_bytes())
        if response.status_code != 200:
            raise UploadError("تعذر ضبط الصورة المصغرة: " + _reason(response))

    def _get(self, resource, **params):
        response = self.session.get(f"{API}/{resource}", params=params, headers=self.auth, timeout=30)
        if response.status_code != 200:
            raise UploadError(f"تعذر الاستعلام {resource}: " + _reason(response))
        return response.json()

    def find_by_marker(self, marker):
        """Video id of a recent upload whose description carries the episode code."""
        channels = self._get("channels", part="contentDetails", mine="true").get("items")
        if not channels:
            raise UploadError("لا توجد قناة مرتبطة بهذا التفويض")
        playlist = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        for item in self._get("playlistItems", part="snippet", playlistId=playlist, maxResults=15).get("items", []):
            if marker in item["snippet"].get("description", ""):
                return item["snippet"]["resourceId"]["videoId"]
        return None
