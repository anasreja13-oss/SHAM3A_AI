"""OAuth 2.0 refresh-token flow."""
import os

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
REQUIRED = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")


class AuthError(RuntimeError):
    pass


def missing_secrets(env=None):
    env = os.environ if env is None else env
    return [name for name in REQUIRED if not env.get(name, "").strip()]


def access_token(env=None, session=requests):
    env = os.environ if env is None else env
    missing = missing_secrets(env)
    if missing:
        raise AuthError("Secrets ناقصة: " + ", ".join(missing))
    response = session.post(TOKEN_URL, timeout=30, data={
        "client_id": env["YOUTUBE_CLIENT_ID"].strip(), "client_secret": env["YOUTUBE_CLIENT_SECRET"].strip(),
        "refresh_token": env["YOUTUBE_REFRESH_TOKEN"].strip(), "grant_type": "refresh_token"})
    if response.status_code != 200:
        error = response.json().get("error", "unknown")
        hint = " (انتهت صلاحية Refresh Token أو أُلغي: أعد إنشاءه حسب الدليل)" if error == "invalid_grant" else ""
        raise AuthError(f"فشل OAuth: {error}{hint}")
    return response.json()["access_token"]
