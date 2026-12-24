import argparse
import json
import shlex
import sys
from prepare_branch import prepare_branch, GitPreparationError
from pathlib import Path
from session_state import save_state
import subprocess
import re

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

class HookArgumentParser(argparse.ArgumentParser):

    def error(self, message: str) -> None:
        raise ValueError(message)


def split_prompt(prompt: str) -> tuple[str, str]:

    argument_lines = []
    task_lines = []

    marker = re.search(
        r"(?m)^#{1,6}[ \t]+My request for Codex:[ \t]*\r?$",
        prompt
    )

    if marker:
        prompt = prompt[marker.end():]

    for line in prompt.splitlines():

        match = re.search(
            r"(?<!\S)--[A-Za-z][A-Za-z0-9_-]*(?=\s|=|$)",
            line
        )

        if match:
            argument_lines.append(
                line[match.start():].strip()
            )

            prefix = line[:match.start()].strip()

            if prefix and prefix not in ("-", "*", "+"):
                task_lines.append(prefix)

        else:
            task_lines.append(line)

    if not argument_lines:
        raise ValueError(
            "請提供 --branch、--comment 或 --pass。"
        )

    command = " ".join(argument_lines)
    task = "\n".join(task_lines).strip()

    return command, task


def parse_arguments(command: str) -> argparse.Namespace:
    parser = HookArgumentParser(
        add_help=False,
        allow_abbrev=False
    )

    parser.add_argument("--branch", type=str)
    parser.add_argument("--comment", type=str)
    parser.add_argument(
        "--pass",
        dest="skip_git",
        action="store_true"
    )

    args = parser.parse_args(shlex.split(command))

    if args.skip_git:
        if args.branch is not None or args.comment is not None:
            raise ValueError(
                "--pass cannot be used with --branch or --comment."
            )

    else:
        if not args.branch or not args.branch.strip():
            raise ValueError("--branch is required.")

        if not args.comment or not args.comment.strip():
            raise ValueError("--comment is required.")

    return args


def main() -> None:

    try:
        data = json.load(sys.stdin.buffer)

        session_id = data["session_id"]
        cwd = data["cwd"]
        prompt = data["prompt"]

        # 1. 驗證 Hook 輸入
        if not isinstance(prompt, str):
            raise ValueError("Prompt must be a string.")

        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("Session ID is required.")

        if not isinstance(cwd, str) or not cwd.strip():
            raise ValueError("Working directory is required.")

        # 2. 解析使用者參數
        command, task = split_prompt(prompt)

        args = parse_arguments(command)

        if not task.strip():
            raise ValueError(
                "Task description is required."
            )

        # 3. 判斷 Git 操作模式
        if args.skip_git:

            branch = None

            instruction = (
                "Keep the current Git branch. "
                "Do not pull, switch or create branches, "
                "commit, push, or create pull requests."
            )

        else:

            branch = prepare_branch(
                branch=args.branch,
                cwd=Path(cwd)
            )

            instruction = (
                f"Use branch {branch} for development. "
                "Git commit, push, and pull request creation "
                "are managed by hooks. "
                "Do not execute them manually."
            )

        # 4. 建立 Session Context
        context = {
            "branch": branch,
            "comment": args.comment,
            "skip_git": args.skip_git
        }

        # 5. 統一保存 Session State
        save_state(session_id, {
            **context,
            "cwd": cwd,
            "status": "ready",
            "review_status": "pending",
            "pr_status": "pending",
            "pull_request_url": None
        })

    except (
        ValueError,
        KeyError,
        TypeError,
        GitPreparationError,
        OSError,
        subprocess.TimeoutExpired
    ) as error:

        print(
            f"開發初始化失敗：\n{error}\n"
            "已暫停後續開發作業。",
            file=sys.stderr
        )

        sys.exit(2)

    # 6. 提供 Session Context 給 Agent
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": (
                f"Session configuration: "
                f"{json.dumps(context, ensure_ascii=False)}\n"
                f"{instruction}"
            )
        }
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()