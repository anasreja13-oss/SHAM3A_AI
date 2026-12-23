"""SHAM3A AI PRODUCTION. Commands: check | run [--now]"""
import argparse
import sys

import config
from core import orchestrator, pipeline
from core.logger import get_logger, redact
from core.settings import load_settings
from core.state_store import StateStore
from youtube.authentication import access_token, missing_secrets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "run"])
    parser.add_argument("--now", action="store_true", help="انشر فوراً دون انتظار الموعد")
    args = parser.parse_args(argv)
    log = get_logger(config.LOGS)
    report = config.OUTPUT / "report.md"
    try:
        settings = load_settings()
        pipeline.check_tools()
        missing = missing_secrets()
        if missing:
            raise RuntimeError("أضف هذه القيم في GitHub Secrets: " + ", ".join(missing))
        if args.command == "check":
            access_token()
            log.info("الإعدادات والمفاتيح سليمة (لم يُرفع أي شيء)")
            orchestrator.write_report(report, "فحص ناجح", ["الإعدادات سليمة", "OAuth يعمل", "لم يُرفع أي فيديو"])
            return 0
        store = StateStore(config.ROOT, config.STATE_DB)
        result = orchestrator.run_daily(settings, store, config.OUTPUT, log, wait=not args.now)
        orchestrator.write_report(report, "نجاح", [f"الحالة: {result['status']}",
                                                   f"الفيديو: https://youtu.be/{result['video_id']}"])
        return 0
    except Exception as exc:
        log.error("فشل: %s", exc)
        orchestrator.write_report(report, "فشل", [redact(f"{type(exc).__name__}: {exc}")])
        return 1


if __name__ == "__main__":
    sys.exit(main())
