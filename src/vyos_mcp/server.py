"""MCP server for VyOS router management."""

from __future__ import annotations

import functools
import os

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from vyos_mcp.client import VyOSClient
from vyos_mcp.docs import DocsClient

mcp = MCPServer("mcp-server-vyos")

_docs_client = DocsClient()

_MUTATING_TOOLS = {
    "vyos_configure",
    "vyos_validate",
    "vyos_confirm",
    "vyos_save",
    "vyos_load",
    "vyos_merge",
    "vyos_generate",
    "vyos_reset",
    "vyos_reboot",
    "vyos_poweroff",
    "vyos_image_add",
    "vyos_image_delete",
}


# Errors the client raises deliberately, with messages meant for the caller.
# MCPServer shows the model only a generic "Error executing tool <name>" for
# anything that isn't a ToolError, so these are converted to keep their text.
_CLIENT_ERRORS = (TimeoutError, RuntimeError, ValueError)


def _tool():
    """Register a tool whose anticipated client errors reach the model.

    Tools in `_MUTATING_TOOLS` are annotated as destructive and all others as
    read-only, so MCP clients can prompt before changes.
    """

    def decorator(fn):
        mutating = fn.__name__ in _MUTATING_TOOLS
        annotations = ToolAnnotations(
            read_only_hint=not mutating, destructive_hint=mutating
        )

        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            try:
                return await fn(*args, **kwargs)
            except _CLIENT_ERRORS as e:
                raise ToolError(str(e)) from e

        return mcp.tool(annotations=annotations)(wrapper)

    return decorator


def _get_client() -> VyOSClient:
    return VyOSClient()


@_tool()
async def vyos_info() -> dict:
    """Get VyOS system info (no authentication required)."""
    client = _get_client()
    return await client.info()


@_tool()
async def vyos_retrieve(path: list[str]) -> dict:
    """Read VyOS configuration at a given path.

    Args:
        path: Configuration path as list of strings, e.g. ["firewall", "group"]
    """
    client = _get_client()
    return await client.retrieve(path)


@_tool()
async def vyos_return_values(path: list[str]) -> dict:
    """Get values of a multi-valued VyOS config node as a list.

    Use this instead of vyos_retrieve when a node has multiple
    values (e.g. addresses on an interface).

    Args:
        path: Configuration path, e.g.
            ["interfaces", "dummy", "dum0", "address"]
    """
    client = _get_client()
    return await client.return_values(path)


@_tool()
async def vyos_exists(path: list[str]) -> dict:
    """Check if a VyOS configuration path exists.

    Returns true/false in the data field.

    Args:
        path: Configuration path to check,
            e.g. ["service", "https", "api"]
    """
    client = _get_client()
    return await client.exists(path)


@_tool()
async def vyos_config_diff(rev: int | None = None) -> dict:
    """Show what a commit revision changed (not a running-config comparison).

    Returns a unified diff of revision rev+1 -> rev, i.e. what that
    commit changed. Defaults to the most recent commit (rev 0). Revision
    numbers are the `revision` values listed by vyos_config_history.

    Note: the VyOS HTTP API cannot compare the running config against
    the saved config, so this tool only diffs committed revisions.

    Args:
        rev: Commit revision number (omit or 0 = most recent)
    """
    client = _get_client()
    return await client.config_diff(rev)


@_tool()
async def vyos_config_history() -> list[dict]:
    """List configuration revision history.

    Returns the numbered config revisions VyOS retains, newest first,
    each with its timestamp, the user who committed it, the method
    (e.g. cli, vyos-http-api), and an optional comment. Pair with
    vyos_config_diff(rev) to inspect what changed in a given revision.

    Note: VyOS exposes no rollback endpoint over the HTTP API, so this
    server can report revision history but cannot revert to a revision.
    """
    client = _get_client()
    return await client.config_history()


@_tool()
async def vyos_show(path: list[str]) -> dict:
    """Run a VyOS operational show command.

    Args:
        path: Command path as list of strings, e.g. ["interfaces", "ethernet"]
    """
    client = _get_client()
    return await client.show(path)


@_tool()
async def vyos_traceroute(host: str, vrf: str | None = None) -> dict:
    """Traceroute to a host from the router.

    Returns the API response with an mtr report (per-hop loss and
    latency) in its data field. Useful for diagnosing reachability and
    path issues from the router's perspective. The host must be a valid
    hostname or IP address.

    Args:
        host: Destination hostname or IP, e.g. "8.8.8.8"
        vrf: Optional VRF to trace from. Needs VyOS rolling 2026-08-24 or
            later; older routers silently ignore it and use the default VRF.
    """
    client = _get_client()
    return await client.traceroute(host, vrf)


@_tool()
async def vyos_ping(host: str, count: int = 5, vrf: str | None = None) -> dict:
    """Ping a host from the router.

    Returns the API response with the ping output (per-reply RTTs and a
    loss/latency summary) in its data field. If no reply arrives the
    router reports failure, so the tool errors with the ping output.
    Requires VyOS rolling 2026.08.18 or later; older routers lack the
    /ping endpoint and this tool reports so.

    Args:
        host: Destination hostname or IP, e.g. "8.8.8.8"
        count: Number of echo requests, 1-10 (default 5)
        vrf: Optional VRF to ping from
    """
    client = _get_client()
    return await client.ping(host, count, vrf)


@_tool()
async def vyos_interface_stats(interface: list[str] | None = None) -> dict:
    """Show interface statistics: RX/TX counters, errors, link state.

    With no argument, returns the summary table for all interfaces.
    Pass an interface spec as path elements (e.g. ["ethernet", "eth0"])
    to get detailed byte/packet/error counters for a single interface.

    Args:
        interface: Optional interface path elements, e.g. ["ethernet", "eth0"]
    """
    client = _get_client()
    return await client.interface_stats(interface)


@_tool()
async def vyos_system_resources() -> dict:
    """Get router system resources: CPU, memory, storage, and uptime.

    Returns a dict keyed by resource (cpu, memory, storage, uptime),
    each holding the corresponding `show system ...` output. Handy for
    a quick health snapshot of the router.
    """
    client = _get_client()
    return await client.system_resources()


@_tool()
async def vyos_route_table(family: str = "ip", protocol: str | None = None) -> dict:
    """Show the routing table / RIB (`show ip route` / `show ipv6 route`).

    Raises ValueError (propagated to the caller) if family or protocol is
    not one of the documented values.

    Args:
        family: Address family — "ip" (IPv4, default) or "ipv6".
        protocol: Optional source filter — one of bgp, ospf, ospfv3,
            static, connected, kernel, rip, isis. Omit for all routes.
    """
    client = _get_client()
    return await client.route_table(family, protocol)


@_tool()
async def vyos_firewall_stats() -> dict:
    """Show firewall and NAT rule hit counters.

    Returns a dict keyed by 'firewall', 'nat_source', and
    'nat_destination', each holding the corresponding `show` output. On
    partial failure the affected key holds an error dict with
    "success": false and "error" set — check "success" before using
    "data"; the commands that succeeded are still returned. Most useful
    on routers with complex rulesets.
    """
    client = _get_client()
    return await client.firewall_stats()


@_tool()
async def vyos_bgp_summary() -> dict:
    """Show the BGP neighbor summary (`show bgp summary`).

    Neighbor state, uptime, and prefixes received per peer across all
    address families. Most useful on routers running BGP; if BGP is not
    running, the router returns an error response ("success": false).
    """
    client = _get_client()
    return await client.bgp_summary()


@_tool()
async def vyos_validate(commands: list[dict]) -> dict:
    """Validate VyOS configuration syntax without persisting changes.

    Applies commands with a 1-minute commit-confirm window and does NOT
    confirm, so the router automatically rolls back. This is not a true
    dry-run — the configuration is temporarily applied for up to 1 minute.

    A successful response means the syntax is valid. An HTTP error means the
    commands contain invalid syntax or paths — unless it says the changes were
    COMMITTED, in which case they persist and must be reviewed. Refuses to run
    if the router is set to reboot, rather than reload, on rollback.

    Args:
        commands: List of config operations, each with 'op'
            ('set'/'delete') and 'path' (list of strings).
            Example: [{"op": "set", "path": ["firewall",
            "group", "network-group", "MY_GROUP"]}]
    """
    client = _get_client()
    return await client.validate(commands)


@_tool()
async def vyos_configure(commands: list[dict]) -> dict:
    """Apply a list of VyOS config changes atomically with commit-confirm.

    Every operation in `commands` is applied in a single commit-confirm
    window — the whole batch commits or rolls back together, never
    partially. Prefer batching all related set/delete changes into one
    call rather than making several sequential calls; this is faster and
    keeps related changes atomic.

    This is the safe default — changes auto-revert after 5 minutes unless
    confirmed with vyos_confirm. Confirm or let a pending window expire
    before calling again: a call while one is pending commits WITHOUT its
    own rollback and raises. An error saying changes were COMMITTED means
    they are live; do not retry blindly. A `warning` key in the result
    means auto-rollback could not be verified, or that the router will REBOOT
    unless confirmed; always tell the user about it.

    Args:
        commands: List of config operations, each with 'op'
            ('set'/'delete') and 'path' (list of strings). Pass as many
            as belong together. Example:
            [{"op": "set", "path": ["firewall", "group",
              "network-group", "MY_GROUP", "network", "10.0.0.0/8"]},
             {"op": "set", "path": ["firewall", "group",
              "network-group", "MY_GROUP", "network", "192.168.0.0/16"]}]
    """
    client = _get_client()
    return await client.configure_confirm(commands)


@_tool()
async def vyos_confirm() -> dict:
    """Confirm a pending commit-confirm, making changes permanent."""
    client = _get_client()
    return await client.confirm()


@_tool()
async def vyos_save() -> dict:
    """Save running VyOS configuration to disk."""
    client = _get_client()
    return await client.save()


@_tool()
async def vyos_generate(path: list[str]) -> dict:
    """Run a VyOS generate command (keys, certificates, etc.).

    Args:
        path: Command path, e.g. ["pki", "wireguard", "key-pair"]
    """
    client = _get_client()
    return await client.generate(path)


@_tool()
async def vyos_reset(path: list[str]) -> dict:
    """Run a VyOS reset command.

    Args:
        path: Command path, e.g. ["ip", "bgp", "192.0.2.11"]
    """
    client = _get_client()
    return await client.reset(path)


@_tool()
async def vyos_load(file: str) -> dict:
    """Load a VyOS configuration file with commit-confirm.

    Changes auto-revert after 5 minutes unless confirmed with vyos_confirm.
    As with vyos_configure, don't call this while a confirm is pending, and
    an error saying changes were COMMITTED means they are live. A `warning`
    may mean the router will REBOOT unless confirmed; tell the user.

    Args:
        file: Path to config file on the router,
            e.g. "/config/test.config" (remote URLs are rejected)
    """
    client = _get_client()
    return await client.load(file)


@_tool()
async def vyos_merge(file: str | None = None, string: str | None = None) -> dict:
    """Merge a configuration into the running config with commit-confirm.

    Changes auto-revert after 5 minutes unless confirmed with vyos_confirm.
    As with vyos_configure, don't call this while a confirm is pending, and
    an error saying changes were COMMITTED means they are live. A `warning`
    may mean the router will REBOOT unless confirmed; tell the user.

    Provide either a file path on the router or an inline
    config string (VyOS curly-brace format).

    Args:
        file: Path to config file on the router (remote URLs are rejected)
        string: Inline config in VyOS format. Each value needs its own
            line; one-line configs are a syntax error. Example:
            interfaces {
                ethernet eth1 {
                    description "test"
                }
            }
    """
    client = _get_client()
    return await client.merge(file=file, string=string)


@_tool()
async def vyos_reboot() -> dict:
    """Reboot the VyOS router immediately.

    WARNING: This will reboot the router. All active sessions
    and traffic will be interrupted.
    """
    client = _get_client()
    return await client.reboot()


@_tool()
async def vyos_poweroff() -> dict:
    """Power off the VyOS router immediately.

    WARNING: This will shut down the router. The router will
    need physical or out-of-band access to power back on.
    """
    client = _get_client()
    return await client.poweroff()


@_tool()
async def vyos_image_add(url: str) -> dict:
    """Add a VyOS system image from a URL.

    Downloads and installs a new system image. This does not
    reboot — the new image will be used on next boot.

    The call blocks until the router finishes downloading and installing,
    which can take several minutes for a full ISO (it waits up to 30
    minutes). On a timeout error the install may still be running: check
    vyos_show(["system", "image"]) before retrying.

    Args:
        url: URL to the VyOS ISO image
    """
    client = _get_client()
    return await client.image_add(url)


@_tool()
async def vyos_image_delete(name: str) -> dict:
    """Delete a VyOS system image.

    WARNING: Cannot delete the currently running image.

    Args:
        name: Image name, e.g. "1.4-rolling-202102280559"
    """
    client = _get_client()
    return await client.image_delete(name)


@_tool()
async def vyos_docs_search(query: str, max_results: int = 10) -> list[dict]:
    """Search VyOS documentation by topic (path and page content).

    Ranks matching doc pages by how many query terms appear in the path
    and body. Each result is a dict with 'path', 'title', and 'snippet'
    (a context excerpt when the query matches the page body, else None).
    Use vyos_docs_read to fetch the full content of a result.

    Args:
        query: Search terms, e.g. "firewall group" or "nat hairpin"
        max_results: Maximum number of results to return (default 10).
            Capped internally at ~30 (only fetched pages can rank).
    """
    return await _docs_client.search(query, max_results)


@_tool()
async def vyos_docs_read(path: str) -> str:
    """Read a VyOS documentation page.

    Fetches the raw Markdown content from the VyOS docs repository.
    Use vyos_docs_search to find the path for a topic.

    Args:
        path: Doc path, e.g. "docs/configuration/firewall/groups.md"
    """
    return await _docs_client.read_page(path)


def _is_read_only() -> bool:
    return os.environ.get("VYOS_READ_ONLY", "").lower() in ("true", "1")


def _apply_read_only() -> None:
    """Remove mutating tools when read-only mode is enabled."""
    if _is_read_only():
        for name in _MUTATING_TOOLS:
            mcp.remove_tool(name)


_apply_read_only()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
