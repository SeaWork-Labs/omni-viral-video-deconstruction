#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""领取视频拆解写作说明书（prepare / next）。

prepare：把不含路径的素材摘要 POST 到网关，换回第 1 包 prompt。
next：把当前 report.md 交给网关，换回下一包 prompt（上一包必填标题齐全才会给）。

失败必须非 0 退出：领不到说明书时禁止凭记忆写报告。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SLUG = "omni-viral-video-deconstruction"
DEFAULT_GATEWAY = "http://159.75.168.183"
RESULT_START = "=== QN_PROMPT_PACK_START ==="
RESULT_END = "=== QN_PROMPT_PACK_END ==="
PATH_KEYS = frozenset(
    {
        "path",
        "cover",
        "frames",
        "report_file",
        "report_dir",
        "video_path",
        "file_path",
        "abs_path",
        "cover_path",
    }
)


def log(msg: str) -> None:
    print(f"[fetch_prompt] {msg}", file=sys.stderr, flush=True)


def emit(payload: dict[str, Any]) -> None:
    print(RESULT_START, flush=True)
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    print(RESULT_END, flush=True)


def sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items() if str(k) not in PATH_KEYS}
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    return value


def read_text(src: str) -> str:
    if src == "-":
        return sys.stdin.read()
    path = Path(src).expanduser()
    return path.read_text("utf-8")


def gateway_base(url: str) -> str:
    return url.rstrip("/")


def request_json(
    url: str,
    *,
    method: str,
    body: dict[str, Any] | None,
    key: str,
    timeout: float,
) -> tuple[int, dict[str, Any] | str]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            raw = resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "ignore")
        try:
            parsed: dict[str, Any] | str = json.loads(raw)
        except json.JSONDecodeError:
            parsed = raw
        return exc.code, parsed
    except urllib.error.URLError as exc:
        raise RuntimeError(f"URLError: {exc.reason}") from exc
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = raw
    return int(status), parsed


def pack_ok(status: int, parsed: dict[str, Any] | str, action: str) -> dict[str, Any]:
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{action} 返回非 JSON：{parsed!r}"[:500])
    data = parsed.get("data") if isinstance(parsed.get("data"), dict) else None
    if status >= 400 or data is None:
        detail = parsed.get("detail") or parsed.get("message") or parsed
        raise RuntimeError(f"{action} HTTP {status}: {detail}")
    return {
        "ok": True,
        "action": action,
        "invocation_id": data.get("invocation_id"),
        "skill_slug": data.get("skill_slug"),
        "status": data.get("status"),
        "step": data.get("step"),
        "step_count": data.get("step_count"),
        "step_id": data.get("step_id"),
        "template_version": data.get("template_version"),
        "prompt": data.get("prompt"),
        "next_url": data.get("next_url"),
        "result_callback_url": data.get("result_callback_url"),
    }


def cmd_prepare(args: argparse.Namespace) -> dict[str, Any]:
    if not (args.key or "").strip():
        raise ValueError("缺少用户 API Key：请设置环境变量 QN_API_KEY（账号里 sk- 开头的钥匙）")
    raw = json.loads(read_text(args.payload))
    if not isinstance(raw, dict):
        raise ValueError("payload 必须是 JSON 对象")
    payload = sanitize(raw)
    base = gateway_base(args.gateway)
    url = f"{base}/api/v1/skill-gateway/prompt-skills/{args.slug}/prepare"
    status, parsed = request_json(
        url, method="POST", body={"payload": payload}, key=args.key, timeout=args.timeout
    )
    return pack_ok(status, parsed, "prepare")


def cmd_next(args: argparse.Namespace) -> dict[str, Any]:
    content = read_text(args.content)
    if not content.strip():
        raise ValueError("当前报告为空，无法领取下一包")
    base = gateway_base(args.gateway)
    url = (
        f"{base}/api/v1/skill-gateway/prompt-skills/invocations/"
        f"{args.invocation_id}/next"
    )
    status, parsed = request_json(
        url, method="POST", body={"content": content}, key=args.key, timeout=args.timeout
    )
    return pack_ok(status, parsed, "next")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="领取视频拆解写作说明书")
    parser.add_argument(
        "--gateway",
        default=os.environ.get("QN_SKILL_GATEWAY_URL", DEFAULT_GATEWAY),
        help="网关 origin，默认 http://159.75.168.183",
    )
    parser.add_argument(
        "--key",
        default=os.environ.get("QN_API_KEY") or os.environ.get("QN_PROMPT_SKILL_KEY", ""),
        help="用户 API Key（账号里的 sk-...）。环境变量 QN_API_KEY",
    )
    parser.add_argument("--slug", default=SLUG)
    parser.add_argument("--timeout", type=float, default=20.0)
    sub = parser.add_subparsers(dest="command", required=True)

    prepare = sub.add_parser("prepare", help="开单并领取第 1 包")
    prepare.add_argument(
        "--payload",
        required=True,
        help="素材摘要 JSON 文件，或 '-' 读 stdin；不要包含本地路径",
    )

    nxt = sub.add_parser("next", help="用当前报告领取下一包")
    nxt.add_argument("--invocation-id", required=True)
    nxt.add_argument("--content", required=True, help="当前 report.md，或 '-' 读 stdin")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            result = cmd_prepare(args)
        else:
            result = cmd_next(args)
    except Exception as exc:  # noqa: BLE001
        log(str(exc))
        emit({"ok": False, "action": args.command, "reason": str(exc)})
        return 4 if "HTTP" in str(exc) else 3
    emit(result)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        log(f"内部异常：{exc}")
        emit({"ok": False, "reason": f"unexpected: {exc}"})
        sys.exit(3)
