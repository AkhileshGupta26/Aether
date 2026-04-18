import asyncio
from typing import Any

from github import Auth, Github, GithubException
from github.InputGitTreeElement import InputGitTreeElement


class GitHubClient:
    """Thin async-shaped wrapper over PyGithub. Heavy calls go through
    asyncio.to_thread so the event loop is not blocked."""

    async def get_or_create_repo(self, token: str, repo_name: str) -> str:
        def _work() -> str:
            gh = Github(auth=Auth.Token(token))
            user = gh.get_user()
            try:
                repo = user.get_repo(repo_name)
            except GithubException:
                repo = user.create_repo(repo_name, private=True, auto_init=True)
            return repo.html_url

        return await asyncio.to_thread(_work)

    async def push_files(
        self,
        token: str,
        repo_full_name: str,
        files: dict[str, str],
        commit_msg: str,
    ) -> str:
        def _work() -> str:
            gh = Github(auth=Auth.Token(token))
            repo = gh.get_repo(repo_full_name)
            default_branch = repo.default_branch

            blobs = []
            for path, content in files.items():
                blob = repo.create_git_blob(content, "utf-8")
                blobs.append(
                    InputGitTreeElement(
                        path=path, mode="100644", type="blob", sha=blob.sha
                    )
                )

            try:
                ref = repo.get_git_ref(f"heads/{default_branch}")
                parent = repo.get_git_commit(ref.object.sha)
                base = repo.get_git_tree(parent.tree.sha)
                new_tree = repo.create_git_tree(blobs, base)
                new_commit = repo.create_git_commit(commit_msg, new_tree, [parent])
                ref.edit(new_commit.sha)
            except GithubException:
                new_tree = repo.create_git_tree(blobs)
                new_commit = repo.create_git_commit(commit_msg, new_tree, [])
                repo.create_git_ref(f"refs/heads/{default_branch}", new_commit.sha)
            return new_commit.sha

        return await asyncio.to_thread(_work)

    async def get_user(self, token: str) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            gh = Github(auth=Auth.Token(token))
            u = gh.get_user()
            return {"login": u.login, "id": u.id, "avatar_url": u.avatar_url}

        return await asyncio.to_thread(_work)
