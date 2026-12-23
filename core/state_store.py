"""Durable state in the `sham3a-state` branch, written with git plumbing.

A push that is not a fast-forward is rejected, which also serves as the lock
against two runs publishing at once.
"""
import subprocess
from pathlib import Path

BRANCH = "sham3a-state"
FILE = "state.sqlite3"


class StateError(RuntimeError):
    pass


class StateStore:
    def __init__(self, repo_dir, db_path, remote="origin"):
        self.repo, self.db_path, self.remote = str(repo_dir), Path(db_path), remote
        self.parent = None

    def _git(self, *args, data=None, check=True):
        env_args = ["-c", "user.name=sham3a-bot", "-c", "user.email=sham3a-bot@users.noreply.github.com"]
        result = subprocess.run(["git", "-C", self.repo, *env_args, *args], input=data, capture_output=True)
        if check and result.returncode:
            raise StateError(f"git {args[0]}: {result.stderr.decode(errors='replace')[-300:]}")
        return result

    def load(self):
        probe = self._git("ls-remote", "--exit-code", "--heads", self.remote, BRANCH, check=False)
        if probe.returncode == 2:  # first run ever
            return False
        if probe.returncode:
            raise StateError("تعذر الوصول إلى مستودع الحالة؛ لن يُنتج أي شيء تفادياً للتكرار")
        self._git("fetch", "--depth", "1", self.remote, BRANCH)
        self.parent = self._git("rev-parse", "FETCH_HEAD").stdout.decode().strip()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path.write_bytes(self._git("show", f"{self.parent}:{FILE}").stdout)
        return True

    def save(self, message):
        blob = self._git("hash-object", "-w", "--stdin", data=self.db_path.read_bytes()).stdout.decode().strip()
        tree = self._git("mktree", data=f"100644 blob {blob}\t{FILE}\n".encode()).stdout.decode().strip()
        parent = ["-p", self.parent] if self.parent else []
        commit = self._git("commit-tree", tree, *parent, "-m", message).stdout.decode().strip()
        self._git("push", self.remote, f"{commit}:refs/heads/{BRANCH}")
        self.parent = commit
