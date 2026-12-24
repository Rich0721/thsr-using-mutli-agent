import argparse
import json
import shlex
import sys
from prepare_branch import prepare_branch, GitPreparationError
from pathlib import Path
from session_state import save_state

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

class HookArgumentParser(argparse.ArgumentParser):

    def error(self, message: str) -> None:
        raise ValueError(message)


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
    data = json.load(sys.stdin.buffer)
    prompt = data.get("prompt", "").strip()

    command, _, task = prompt.partition("\n")

    try:
        args = parse_arguments(command)

        if not task.strip():
            raise ValueError("Task description is required.")

    except ValueError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)

    context = {
        "branch": args.branch,
        "comment": args.comment,
        "skip_git": args.skip_git
    }

    if args.skip_git:
        instruction = (
            "Keep the current Git branch. "
            "Do not pull, switch or create branches, "
            "automatically commit, or push."
        )
    else:
        try:
            branch = prepare_branch(
                branch=args.branch,
                cwd=Path(data["cwd"])
            )

            instruction = (
                f"Use branch {branch} for development. "
                f"Use the comment as the commit message. "
                "Commit and push after successful validation."
            )
            save_state(data["session_id"], {
                "branch": args.branch,
                "comment": args.comment,
                "skip_git": args.skip_git,
                "cwd": data["cwd"],
                "status": "ready"
            })

        except (GitPreparationError, OSError) as error:
            print(
                f"Git 分支準備失敗：\n{error}\n"
                "已暫停後續開發作業。",
                file=sys.stderr
            )

            sys.exit(2)

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": (
                f"Session configuration: {json.dumps(context)}\n"
                f"{instruction}"
            )
        }
    }))
    


if __name__ == "__main__":
    main()