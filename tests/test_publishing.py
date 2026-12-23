"""Whole daily flow against a local bare git repository and a fake YouTube."""
import subprocess
from datetime import datetime, timezone

import pytest

from core import orchestrator, state_store
from database.database import Database

NOW = datetime(2027, 1, 5, 17, 10, tzinfo=timezone.utc)


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


@pytest.fixture
def clone(tmp_path):
    git("init", "--bare", str(tmp_path / "remote.git"))

    def make(name):
        git("clone", str(tmp_path / "remote.git"), str(tmp_path / name))
        return state_store.StateStore(tmp_path / name, tmp_path / name / "db" / "state.sqlite3")
    return make


class Fake:
    def __init__(self, fail=False, engine="edge-tts", existing=None):
        self.uploads, self.fail, self.existing = 0, fail, existing
        self.sleep = lambda _: None
        self.token = lambda: "fake-token"
        self.client = lambda token, settings: self
        self.engine = engine

    def produce(self, settings, db, run_id, day, out, log):
        return {"voice_engine": self.engine, "video": "v", "thumbnail": "t", "metadata": {}, "checks": {}}

    def upload(self, *args):
        self.uploads += 1
        if self.fail:
            raise RuntimeError("connection lost")
        return "vid123"

    def set_thumbnail(self, *args):
        raise RuntimeError("channel not verified")

    def find_by_marker(self, marker):
        assert marker == "SH-20270105"
        return self.existing


def run(store, fake, settings, log, tmp_path):
    return orchestrator.run_daily(settings, store, tmp_path, log, deps=fake, wait=False, now_utc=NOW)


def test_one_video_per_day_across_fresh_runners(clone, settings, log, tmp_path):
    fake = Fake()
    assert run(clone("a"), fake, settings, log, tmp_path)["status"] == "published"
    assert run(clone("b"), fake, settings, log, tmp_path)["status"] == "already_published"
    assert fake.uploads == 1


def test_lost_upload_response_is_reconciled_not_repeated(clone, settings, log, tmp_path):
    with pytest.raises(RuntimeError):
        run(clone("a"), Fake(fail=True), settings, log, tmp_path)
    second = Fake(existing="vid999")
    assert run(clone("b"), second, settings, log, tmp_path)["video_id"] == "vid999"
    assert second.uploads == 0


def test_failed_reconcile_keeps_the_upload_flag(clone, settings, log, tmp_path):
    with pytest.raises(RuntimeError):
        run(clone("a"), Fake(fail=True), settings, log, tmp_path)
    broken = Fake()

    def down(marker):
        raise RuntimeError("API down")
    broken.find_by_marker = down
    store = clone("b")
    with pytest.raises(RuntimeError):
        run(store, broken, settings, log, tmp_path)
    db = Database(store.db_path)
    assert db.video("2027-01-05")["status"] == "upload_unknown" and broken.uploads == 0
    db.close()


def test_offline_voice_blocks_publishing(clone, settings, log, tmp_path):
    fake = Fake(engine="espeak-ng")
    store = clone("a")
    with pytest.raises(RuntimeError):
        run(store, fake, settings, log, tmp_path)
    db = Database(store.db_path)
    assert fake.uploads == 0 and db.video("2027-01-05")["status"] == "failed"
    db.close()


def test_concurrent_writer_is_rejected(clone, tmp_path):
    first, second = clone("a"), clone("b")
    for store in (first, second):
        store.load()
        Database(store.db_path).close()
    first.save("one")
    with pytest.raises(state_store.StateError):
        second.save("two")


def test_unreachable_state_stops_production(clone):
    store = clone("a")
    store.remote = "/nonexistent/repo"
    with pytest.raises(state_store.StateError):
        store.load()
