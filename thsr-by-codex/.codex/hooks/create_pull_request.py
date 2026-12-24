import json
import subprocess
from pathlib import Path


class PullRequestError(RuntimeError):
    pass


def create_pull_request(
    cwd: Path,
    branch: str,
    comment: str,
    base: str = "main"
) -> str:

    def gh(*args: str) -> str:
        result = subprocess.run(
            ["gh", *args],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60
        )

        if result.returncode != 0:
            raise PullRequestError(
                (result.stderr or result.stdout).strip()
            )

        return result.stdout.strip()

    if branch == base:
        raise PullRequestError(
            "來源分支不可與目標分支相同。"
        )

    # 確認是否已存在 Pull Request
    existing_prs = json.loads(
        gh(
            "pr", "list",
            "--state", "open",
            "--base", base,
            "--head", branch,
            "--json", "number,url"
        )
    )

    if existing_prs:
        return existing_prs[0]["url"]

    # 建立 Pull Request
    body = "\n".join([
        "## Development Summary",
        comment,
        "",
        "## Development Workflow",
        "- [x] System Design",
        "- [x] Programming",
        "- [x] Code Review",
        "- [ ] Human Review",
        "",
        f"Source Branch: `{branch}`",
        f"Target Branch: `{base}`"
    ])

    return gh(
        "pr", "create",
        "--base", base,
        "--head", branch,
        "--title", comment,
        "--body", body
    )