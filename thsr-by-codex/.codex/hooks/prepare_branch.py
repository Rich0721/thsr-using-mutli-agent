import subprocess
from pathlib import Path


class GitPreparationError(RuntimeError):
    pass


def prepare_branch(branch: str, cwd: Path) -> str:

    def git(
        *args: str,
        check: bool = True
    ) -> subprocess.CompletedProcess:

        result = subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace"
        )

        if check and result.returncode != 0:
            raise GitPreparationError(
                (result.stderr or result.stdout).strip()
            )

        return result

    def branch_exists(ref: str) -> bool:
        result = git(
            "show-ref",
            "--verify",
            "--quiet",
            ref,
            check=False
        )

        if result.returncode not in (0, 1):
            raise GitPreparationError(result.stderr.strip())

        return result.returncode == 0

    def merge_branch(ref: str) -> None:
        result = git(
            "merge",
            "--no-edit",
            "--ff",
            ref,
            check=False
        )

        if result.returncode == 0:
            return

        # 取得發生衝突的檔案
        conflicts = git(
            "diff",
            "--name-only",
            "--diff-filter=U"
        ).stdout.strip()

        if conflicts:
            raise GitPreparationError(
                f"合併 {ref} 時發生衝突：\n"
                f"{conflicts}"
            )

        raise GitPreparationError(
            (result.stderr or result.stdout).strip()
        )

    # 1. 驗證 Git Branch 名稱
    validation = git(
        "check-ref-format",
        "--branch",
        branch,
        check=False
    )

    if (
        validation.returncode != 0
        or validation.stdout.strip() != branch
    ):
        raise GitPreparationError(
            f"無效的分支名稱：{branch}"
        )

    # 2. 確認沒有尚未完成的 Merge
    merge_head = git(
        "rev-parse",
        "--verify",
        "--quiet",
        "MERGE_HEAD",
        check=False
    )

    if merge_head.returncode == 0:
        raise GitPreparationError(
            "目前存在尚未完成的 Merge 作業。"
        )

    # 3. 確認工作目錄狀態
    if git("status", "--porcelain").stdout.strip():
        raise GitPreparationError(
            "目前工作目錄存在尚未處理的變更。"
        )

    # 4. 更新遠端分支資訊
    git("fetch", "origin")

    if not branch_exists("refs/remotes/origin/main"):
        raise GitPreparationError("找不到 origin/main。")

    # 5. 判斷分支是否存在
    if branch_exists(f"refs/heads/{branch}"):

        # 本機分支已存在
        git("checkout", "--no-guess", branch)

        # 同步遠端的同名分支
        if branch_exists(f"refs/remotes/origin/{branch}"):
            merge_branch(f"origin/{branch}")

    elif branch_exists(f"refs/remotes/origin/{branch}"):

        # 遠端分支存在，建立本機追蹤分支
        git(
            "checkout",
            "-b",
            branch,
            "--track",
            f"origin/{branch}"
        )

    else:

        # 從最新的遠端 main 建立新分支
        git("checkout", "-b", branch, "origin/main")

    # 6. 與遠端 main 同步
    merge_branch("origin/main")

    return git("branch", "--show-current").stdout.strip()