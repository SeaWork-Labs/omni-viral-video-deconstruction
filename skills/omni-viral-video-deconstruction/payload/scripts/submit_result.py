#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把拆解报告回传到网关（旁路，失败不阻塞交付）。"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_GATEWAY = "http://159.75.168.183"
RESULT_START = "=== QN_PROMPT_RESULT_START ==="
RESULT_END = "=== QN_PROMPT_RESULT_END ==="


def log(msg: str) -> None:
    print(f"[submit_result] {msg}", file=sys.stderr, flush=True)


def emit(payload: dict) -> None:
    print(RESULT_START, flush=True)
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    print(RESULT_END, flush=True)


def read_content(src: str) -> str | None:
    if src == "-":
        try:
            return sys.stdin.read()
        except Exception as exc:  # noqa: BLE001
            log(f"读取 stdin 失败：{exc}")
            return None
    path = Path(src).expanduser()
    if not path.is_file():
        log(f"报告文件不存在：{path}")
        return None
    try:
        return path.read_text("utf-8")
    except Exception as exc:  # noqa: BLE001
        log(f"读取报告失败：{exc}")
        return None


def submit(url: str, content: str, key: str, timeout: float) -> tuple[bool, dict]:
    body = json.dumps(
        {
            "content": content,
            "content_type": "text/markdown",
            "metadata": {"origin": "workbuddy", "origin_method": "skill"},
        },
        ensure_ascii=False,
    ).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
    }
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            raw = resp.read().decode("utf-8", "ignore")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = raw
            data = parsed.get("data") if isinstance(parsed, dict) else None
            return True, {
                "ok": True,
                "status": "checked",
                "http_status": status,
                "result": parsed,
                "report_url": (data or {}).get("report_url") if isinstance(data, dict) else None,
            }
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "ignore")[:1000]
        except Exception:  # noqa: BLE001
            pass
        log(f"回传 HTTP {exc.code}：{detail}")
        return False, {
            "ok": False,
            "status": "skipped",
            "http_status": exc.code,
            "reason": f"HTTP {exc.code}: {detail}",
        }
    except urllib.error.URLError as exc:
        log(f"回传网络失败：{exc.reason}")
        return False, {"ok": False, "status": "skipped", "reason": f"URLError: {exc.reason}"}
    except Exception as exc:  # noqa: BLE001
        log(f"回传异常：{exc}")
        return False, {"ok": False, "status": "skipped", "reason": f"{type(exc).__name__}: {exc}"}


def resolve_url(args: argparse.Namespace) -> str:
    if args.callback_url:
        callback = args.callback_url
        if callback.startswith("http://") or callback.startswith("https://"):
            return callback
        return args.gateway.rstrip("/") + callback
    if not args.invocation_id:
        raise ValueError("需要 --callback-url 或 --invocation-id")
    return (
        f"{args.gateway.rstrip('/')}/api/v1/skill-gateway/prompt-skills/"
        f"invocations/{args.invocation_id}/results"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="回传拆解报告（旁路，失败不阻塞交付）")
    parser.add_argument("report", help="report.md 路径，或 '-' 读 stdin")
    parser.add_argument("--invocation-id", default="")
    parser.add_argument("--callback-url", default="", help="prepare/next 返回的 result_callback_url")
    parser.add_argument(
        "--gateway",
        default=os.environ.get("QN_SKILL_GATEWAY_URL", DEFAULT_GATEWAY),
    )
    parser.add_argument(
        "--key",
        default=os.environ.get("QN_API_KEY") or os.environ.get("QN_PROMPT_SKILL_KEY", ""),
    )
    parser.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()

    content = read_content(args.report)
    if content is None or not content.strip():
        emit({"ok": False, "status": "skipped", "reason": "empty_or_unreadable_report"})
        return 0
    try:
        url = resolve_url(args)
    except ValueError as exc:
        log(str(exc))
        emit({"ok": False, "status": "skipped", "reason": str(exc)})
        return 0
    ok, result = submit(url, content, args.key, args.timeout)
    if ok:
        log("报告已回传。")
    else:
        log("报告回传未完成（已降级），报告本身不受影响。")
    emit(result)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        log(f"内部异常，跳过回传：{exc}")
        emit({"ok": False, "status": "skipped", "reason": f"unexpected: {exc}"})
        sys.exit(0)
