from typing import AsyncIterator

from e2b import AsyncSandbox

from config import get_settings


class AetherSandbox:
    async def create(self) -> AsyncSandbox:
        s = get_settings()
        return await AsyncSandbox.create(
            api_key=s.e2b_api_key,
            timeout=s.build_timeout_seconds,
        )

    async def write_files(self, sb: AsyncSandbox, files: dict[str, str]) -> None:
        for path, content in files.items():
            await sb.files.write(path, content)

    async def npm_install(self, sb: AsyncSandbox) -> AsyncIterator[str]:
        proc = await sb.commands.run(
            "corepack enable && pnpm install",
            background=True,
            timeout=240,
        )
        try:
            async for line in proc.stdout:
                yield line
        finally:
            await proc.wait()

    async def run_build(self, sb: AsyncSandbox) -> tuple[bool, str]:
        try:
            res = await sb.commands.run("pnpm build", timeout=240)
            logs = (res.stdout or "") + "\n" + (res.stderr or "")
            return res.exit_code == 0, logs
        except Exception as e:  # noqa: BLE001
            return False, f"sandbox error: {e}"

    async def run_dev(self, sb: AsyncSandbox) -> AsyncIterator[str]:
        proc = await sb.commands.run("pnpm dev --port 3000", background=True)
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
