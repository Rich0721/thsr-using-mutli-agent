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
    state = None
    session_id = None
    agent_type = "unknown"

    try:
        data = json.load(sys.stdin.buffer)

        session_id = data["session_id"]
        agent_type = data["agent_type"]

        state = load_state(session_id)

        # --pass 模式不執行 Git 或 PR
        if state["skip_git"]:
            print(json.dumps({"continue": True}))
            return

        if state["status"] != "ready":
            raise GitOperationError(
                "先前的 Git 作業尚未完成。"
            )

        cwd = Path(state["cwd"])
        branch = state["branch"]
        comment = state["comment"]

        # 1. 驗證目前分支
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

        # 2. 確認沒有尚未解決的衝突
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

        # 3. 確認沒有尚未完成的 Merge
        merge_head = git(
            cwd,
            "rev-parse",
            "--verify",
            "--quiet",
            "MERGE_HEAD",
            check=False
        )

        if merge_head.returncode != 1:
            raise GitOperationError(
                "目前存在尚未完成的 Merge，"
                "或無法確認 Merge 狀態。"
            )

        # 4. Git Add
        git(cwd, "add", "-A")

        # 5. Git Commit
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

        # 6. Git Push
        git(
            cwd,
            "push",
            "--set-upstream",
            "origin",
            f"HEAD:refs/heads/{branch}"
        )

        message = f"[{agent_type}] Git Push 成功。"

        # 7. Code Review 通過後建立 PR
        if agent_type == "code-review-agent":

            if state.get("review_status") == "passed":

                pr_url = create_pull_request(
                    cwd=cwd,
                    branch=branch,
                    comment=comment,
                    base="main"
                )

                state["pull_request_url"] = pr_url
                state["pr_status"] = "created"

                save_state(session_id, state)

                message += (
                    f"\nPull Request 建立成功：{pr_url}"
                )

            else:
                message += (
                    "\nCode Review 尚未確認通過，"
                    "暫不建立 Pull Request。"
                )

        result = {
            "continue": True,
            "systemMessage": message
        }

    except (
        GitOperationError,
        PullRequestError,
        OSError,
        subprocess.TimeoutExpired,
        ValueError,
        KeyError,
        TypeError
    ) as error:

        reason = str(error)

        if isinstance(state, dict) and session_id is not None:

            state["status"] = "blocked"
            state["error"] = reason

            try:
                save_state(session_id, state)

            except OSError as save_error:
                reason += (
                    f"\n無法保存 Session 狀態：{save_error}"
                )

        result = {
            "continue": False,
            "stopReason": reason,
            "systemMessage": (
                f"[{agent_type}] Git 作業失敗：{reason}"
            )
        }

    # 統一輸出一份 JSON
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()