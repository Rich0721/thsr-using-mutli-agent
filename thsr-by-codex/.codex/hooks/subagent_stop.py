import json
import subprocess
import sys
from pathlib import Path

from session_state import load_state, save_state
from create_pull_request import (
    create_pull_request,
    PullRequestError
)


sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


class GitOperationError(RuntimeError):
    pass


def git(
    cwd: Path,
    *args: str,
    check: bool = True
) -> subprocess.CompletedProcess:

    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60
    )

    if check and result.returncode != 0:
        raise GitOperationError(
            (result.stderr or result.stdout).strip()
        )

    return result


def main() -> None:
    data = json.load(sys.stdin.buffer)

    session_id = data["session_id"]
    agent_type = data["agent_type"]
    state = load_state(session_id)

    # --pass 模式不進行 Commit 或 Push
    if state["skip_git"]:
        print(json.dumps({"continue": True}))
        return

    cwd = Path(state["cwd"])
    branch = state["branch"]
    comment = state["comment"]

    try:
        if state["status"] != "ready":
            raise GitOperationError(
                "先前的 Git 作業尚未完成。"
            )

        # 確認目前分支是否正確
        current_branch = git(
            cwd,
            "branch",
            "--show-current"
        ).stdout.strip()

        if current_branch != branch:
            raise GitOperationError(
                f"目前分支為 {current_branch}，"
                f"預期分支為 {branch}。"
            )

        # 確認沒有尚未解決的衝突
        conflicts = git(
            cwd,
            "diff",
            "--name-only",
            "--diff-filter=U"
        ).stdout.strip()

        if conflicts:
            raise GitOperationError(
                f"存在尚未解決的衝突：\n{conflicts}"
            )

        # 確認沒有尚未完成的 Merge
        merge_head = git(
            cwd,
            "rev-parse",
            "--verify",
            "--quiet",
            "MERGE_HEAD",
            check=False
        )

        if merge_head.returncode == 0:
            raise GitOperationError(
                "目前存在尚未完成的 Merge。"
            )

        # 將檔案變更加入暫存區
        git(cwd, "add", "-A")

        # 確認是否存在需要 Commit 的變更
        changes = git(
            cwd,
            "diff",
            "--cached",
            "--quiet",
            check=False
        )

        if changes.returncode == 1:
            commit_message = f"[{agent_type}] {comment}"

            git(
                cwd,
                "commit",
                "-m",
                commit_message
            )

        elif changes.returncode != 0:
            raise GitOperationError(
                "無法檢查 Git 暫存區。"
            )

        # Push 至指定遠端分支
        git(
            cwd,
            "push",
            "--set-upstream",
            "origin",
            f"HEAD:refs/heads/{branch}"
        )

        print(json.dumps({
            "continue": True,
            "systemMessage": f"[{agent_type}] Git Push 成功。"
        }))

        if (
            agent_type == "code-review-agent"
            and state.get("review_status") == "passed"
        ):
            pr_url = create_pull_request(
                cwd=cwd,
                branch=branch,
                comment=comment,
                base="main"
            )

            state["pull_request_url"] = pr_url
            state["status"] = "pr_created"

            save_state(session_id, state)

            print(json.dumps({
                "continue": True,
                "systemMessage": (
                    f"Pull Request 建立成功：{pr_url}"
                )
            }, ensure_ascii=False))

    except (
        GitOperationError,
        OSError,
        subprocess.TimeoutExpired
    ) as error:

        state["status"] = "blocked"
        state["error"] = str(error)

        save_state(session_id, state)

        print(json.dumps({
            "continue": False,
            "stopReason": str(error),
            "systemMessage": (
                f"[{agent_type}] Git 作業失敗：{error}"
            )
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()