from typing import AsyncIterator

from e2b import AsyncSandbox

from config import get_settings


class AetherSandbox:
    async def create(self) -> AsyncSandbox:
        s = get_settings()
        return await AsyncSandbox.create(
            api_key=s.e2b_api_key,
            timeout=s.sandbox_idle_timeout_minutes * 60,
        )

    async def write_files(self, sb: AsyncSandbox, files: dict[str, str]) -> None:
        import asyncio
        await asyncio.gather(*(sb.files.write(path, content) for path, content in files.items()))

    async def npm_install(self, sb: AsyncSandbox) -> AsyncIterator[tuple[str, int | None]]:
        # Use npm as it is the most standard for Next.js 15
        proc = await sb.commands.run(
            "npm install --no-audit --no-fund --prefer-offline --legacy-peer-deps",
            background=True,
            timeout=600,
        )
        try:
            # Merge stdout and stderr for the user to see progress
            async for line in proc.stdout:
                yield line, None
            async for line in proc.stderr:
                yield f"ERR: {line}", None
        finally:
            res = await proc.wait()
            if res.exit_code != 0:
                # Debug: list files if install failed
                ls = await sb.commands.run("ls -la")
                yield f"--- Debug: Files in sandbox ---\n{ls.stdout}\n{ls.stderr}", None
            yield f"--- Installation finished with exit code {res.exit_code} ---", res.exit_code

    async def run_build(self, sb: AsyncSandbox) -> tuple[bool, str]:
        try:
            # Standard Next.js build command
            res = await sb.commands.run("npm run build", timeout=600)
            logs = (res.stdout or "") + "\n" + (res.stderr or "")
            return res.exit_code == 0, logs
        except Exception as e:  # noqa: BLE001
            return False, f"Build execution error: {e}"

    async def run_dev(self, sb: AsyncSandbox) -> AsyncIterator[str]:
        proc = await sb.commands.run("npm run dev -- --port 3000", background=True)
        async for line in proc.stdout:
            yield line

    async def preview_url(self, sb: AsyncSandbox) -> str:
        host = sb.get_host(3000)
        return f"https://{host}"

    async def close(self, sb: AsyncSandbox) -> None:
        try:
            await sb.kill()
        except Exception:  # noqa: BLE001
            return
