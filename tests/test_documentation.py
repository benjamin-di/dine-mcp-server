"""Distribution contracts: documented tools and synthetic fixture privacy."""

from __future__ import annotations

import json
import re
import shlex
import tomllib
from pathlib import Path

from fastmcp import Client

from dine_mcp.server import create_server

ROOT = Path(__file__).resolve().parents[1]


async def test_readme_tools_match_the_surface(make_app):
    async with Client(create_server(make_app(), stdio=True)) as client:
        names = {tool.name for tool in await client.list_tools()}
    readme = (ROOT / "README.md").read_text()
    documented = set(re.findall(r"\| `(?P<name>dine_[a-z_]+)\(", readme))
    assert names == documented


def test_fixtures_have_no_contact_records_credentials_or_private_references():
    forbidden = re.compile(r"op://|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", re.I)
    sensitive_keys = {"authorization", "cookie", "password", "access_token", "refresh_token", "email", "phone"}

    def walk(value):
        if isinstance(value, dict):
            assert not sensitive_keys.intersection(str(key).lower() for key in value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    for path in (ROOT / "tests" / "fixtures").rglob("*"):
        if not path.is_file():
            continue
        raw = path.read_text()
        assert not forbidden.search(raw), path
        if path.suffix == ".json" and path.name != "tool_surface.json":
            walk(json.loads(raw))


def test_published_setup_matches_package():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    registry = json.loads((ROOT / "server.json").read_text())
    package = registry["packages"][0]
    readme = (ROOT / project["readme"]).read_text()
    assert f"<!-- mcp-name: {registry['name']} -->" in readme
    assert registry["version"] == package["version"] == project["version"]
    assert package["identifier"] == project["name"]
    assert f"dine-mcp-server:{project['version']}" in (ROOT / "compose.yml").read_text()
    for version in re.findall(r"Release: (\d+\.\d+\.\d+)", readme):
        assert version == project["version"]


def test_readme_clients_launch_registry_transport():
    package = json.loads((ROOT / "server.json").read_text())["packages"][0]
    expected = [package["runtimeHint"], package["identifier"]]
    for arg in package["packageArguments"]:
        expected.extend([arg["name"], arg["value"]])
    readme = (ROOT / "README.md").read_text()
    configs = [json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", readme, re.DOTALL)]
    servers = [config["mcpServers"]["dine"] for config in configs if "mcpServers" in config]
    assert servers
    for line in readme.splitlines():
        if line.startswith(("claude mcp add ", "codex mcp add ")):
            assert shlex.split(line)[5:] == expected
        if line.startswith("code --add-mcp "):
            servers.append(json.loads(shlex.split(line)[2]))
    for server in servers:
        assert [server["command"], *server["args"]] == expected
