"""Fake credentials and a fake HTTP session: nothing leaves the machine."""
import pytest

from youtube import authentication, metadata
from youtube.uploader import UploadError, YouTube

META = {"title": "t", "description": "d SH-20270101", "tags": ["a"]}


class Response:
    def __init__(self, code=200, body=None, headers=None):
        self.status_code, self.body, self.headers = code, body or {}, headers or {}

    def json(self):
        return self.body


class Session:
    def __init__(self, post=(), put=(), get=()):
        self.queues = {"post": list(post), "put": list(put), "get": list(get)}
        self.calls = []

    def _next(self, verb, url, kw):
        self.calls.append((verb, url, kw))
        return self.queues[verb].pop(0)

    def post(self, url, **kw):
        return self._next("post", url, kw)

    def put(self, url, **kw):
        return self._next("put", url, kw)

    def get(self, url, **kw):
        return self._next("get", url, kw)


def test_missing_secrets_named_without_values():
    with pytest.raises(authentication.AuthError) as error:
        authentication.access_token({"YOUTUBE_CLIENT_ID": "SECRETVALUE"})
    assert "YOUTUBE_REFRESH_TOKEN" in str(error.value) and "SECRETVALUE" not in str(error.value)


def test_expired_refresh_token():
    env = {k: "fake" for k in authentication.REQUIRED}
    with pytest.raises(authentication.AuthError, match="Refresh Token"):
        authentication.access_token(env, Session(post=[Response(400, {"error": "invalid_grant"})]))


def test_privacy_is_always_public(settings):
    tampered = {**settings, "youtube": {**settings["youtube"], "privacy": "private"}}
    assert metadata.request_body(META, tampered)["status"]["privacyStatus"] == "public"


def test_upload_resumes_and_returns_id(tmp_path, settings):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"0123456789")
    session = Session(post=[Response(200, headers={"Location": "https://upload"})],
                      put=[Response(503), Response(308, headers={"Range": "bytes=0-3"}), Response(201, {"id": "abc"})])
    assert YouTube("tok", settings, session, sleep=lambda _: None).upload(video, META) == "abc"
    assert session.calls[-1][2]["data"] == b"456789"


def test_quota_error_is_reported(tmp_path, settings):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x")
    body = {"error": {"errors": [{"reason": "quotaExceeded"}], "message": "quota"}}
    with pytest.raises(UploadError, match="quotaExceeded"):
        YouTube("tok", settings, Session(post=[Response(403, body)])).upload(video, META)
