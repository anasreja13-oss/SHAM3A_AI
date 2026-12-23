"""Daily production run: claim the day, produce, upload once, record everything."""
import time
from pathlib import Path

from core import pipeline, timeutil
from database.database import Database, dump_json
from youtube.authentication import access_token
from youtube.uploader import YouTube


class Deps:
    """Injection points so tests can run the whole flow without YouTube."""
    token = staticmethod(access_token)
    client = staticmethod(YouTube)
    produce = staticmethod(pipeline.produce)
    sleep = staticmethod(time.sleep)


def retry(action, attempts, log, sleep):
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except Exception as exc:
            log.warning("المحاولة %d فشلت: %s", attempt, exc)
            if attempt == attempts:
                raise
            sleep(10 * attempt)


def run_daily(settings, store, out_dir, log, deps=Deps, wait=True, now_utc=None):
    day = timeutil.local_now(settings, now_utc).date().isoformat()
    marker = f"SH-{day.replace('-', '')}"
    store.load()
    db = Database(store.db_path)

    def persist(label):
        db.conn.commit()
        store.save(f"state {day}: {label}")

    stage = "preflight"
    try:
        previous = db.video(day)
        if previous and previous["status"] == "published":
            log.info("فيديو اليوم منشور مسبقاً: %s", previous["video_id"])
            return {"status": "already_published", "video_id": previous["video_id"]}
        client = deps.client(deps.token(), settings)
        if previous and previous["status"] in ("uploading", "upload_unknown"):
            stage = "reconcile"
            found = client.find_by_marker(marker)
            if found:
                db.set_video(day, day, "published", video_id=found)
                persist("reconciled")
                return {"status": "published", "video_id": found, "reconciled": True}
            log.info("لا يوجد رفع سابق بهذا الرمز؛ إعادة المحاولة")
        stage = "claim"
        db.set_video(day, day, "claimed")
        persist("claimed")
        stage = "produce"
        result = retry(lambda: deps.produce(settings, db, day, day, out_dir, log), 2, log, deps.sleep)
        if result["voice_engine"] != "edge-tts" and not settings["allow_offline_voice_publish"]:
            raise RuntimeError("استُعمل الصوت البديل؛ النشر متوقف (allow_offline_voice_publish=false)")
        if wait:
            seconds = timeutil.seconds_to_wait(settings)
            if seconds:
                log.info("انتظار %.0f دقيقة حتى موعد النشر", seconds / 60)
                deps.sleep(seconds)
        stage = "upload"
        client = deps.client(deps.token(), settings)  # fresh token after waiting
        db.set_video(day, day, "uploading")
        persist("uploading")
        try:
            video_id = client.upload(result["video"], result["metadata"], settings["youtube"]["notify_subscribers"])
        except Exception:
            db.set_video(day, day, "upload_unknown")
            raise
        db.set_video(day, day, "published", video_id=video_id, result=dump_json(result["checks"]))
        retry(lambda: persist("published"), 3, log, deps.sleep)
        stage = "thumbnail"
        try:
            client.set_thumbnail(video_id, result["thumbnail"])
        except Exception as exc:  # the video is already public; report only
            log.warning("%s", exc)
            db.log_error(day, stage, str(exc))
            persist("thumbnail-failed")
        log.info("نُشر الفيديو: https://youtu.be/%s", video_id)
        return {**result, "status": "published", "video_id": video_id}
    except Exception as exc:
        db.log_error(day, stage, f"{type(exc).__name__}: {exc}")
        row = db.video(day)
        if row and row["status"] not in ("published", "uploading", "upload_unknown"):
            db.set_video(day, day, "failed")
        try:
            persist(f"failed at {stage}")
        except Exception as save_error:
            log.error("تعذر حفظ الحالة: %s", save_error)
        raise
    finally:
        db.close()


def write_report(path, title, lines):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n" + "\n".join(f"- {line}" for line in lines) + "\n", encoding="utf-8")
