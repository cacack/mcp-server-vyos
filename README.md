# mcp-server-vyos

[![CI](https://github.com/cacack/mcp-server-vyos/actions/workflows/ci.yml/badge.svg)](https://github.com/cacack/mcp-server-vyos/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/cacack/mcp-server-vyos/graph/badge.svg)](https://codecov.io/gh/cacack/mcp-server-vyos)
[![PyPI](https://img.shields.io/pypi/v/mcp-server-vyos)](https://pypi.org/project/mcp-server-vyos/)
[![Python](https://img.shields.io/pypi/pyversions/mcp-server-vyos)](https://pypi.org/project/mcp-server-vyos/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

MCP server for VyOS router management via the HTTPS REST API. Provides both router management tools and live VyOS documentation lookup.

## Installation

Install with [uv](https://docs.astral.sh/uv/):

```bash
uv tool install mcp-server-vyos
```

Upgrade to the latest release:

```bash
uv tool upgrade mcp-server-vyos
```

Alternatively, skip the install and let `uvx` fetch the server on demand -- see
[Claude Code](#claude-code) below.

## Configuration

Set environment variables:

- `VYOS_URL` — Router API endpoint (e.g., `https://vyos.example.com`)
- `VYOS_API_KEY` — API key for authentication
- `VYOS_READ_ONLY` — Set to `true` to disable all mutating tools (config changes, reboot, poweroff, etc.)
- `VYOS_DOCS_BRANCH` — Branch of `vyos/vyos-documentation` used for docs lookup (default: `rolling`)

### VyOS Router Setup

Enable the HTTPS API on your VyOS router:

```bash
configure
set service https api keys id my-mcp-key key <your-api-key>
set service https api rest
commit
save
```

### Claude Code

Add to your MCP client configuration:

```json
{
  "mcpServers": {
    "vyos": {
      "command": "mcp-server-vyos",
      "env": {
        "VYOS_URL": "https://vyos.example.com",
        "VYOS_API_KEY": "your-api-key"
      }
    }
  }
}
```

Without installing first, run it through `uvx` instead -- replace the `command`
line above with:

```json
      "command": "uvx",
      "args": ["mcp-server-vyos"],
```

### Read-Only Mode

For safe, query-only access (monitoring, investigation, documentation lookup), enable read-only mode:

```json
{
  "mcpServers": {
    "vyos": {
      "command": "mcp-server-vyos",
      "env": {
        "VYOS_URL": "https://vyos.example.com",
        "VYOS_API_KEY": "your-api-key",
        "VYOS_READ_ONLY": "true"
      }
    }
  }
}
```

This registers only non-mutating tools: `vyos_info`, `vyos_retrieve`, `vyos_return_values`, `vyos_exists`, `vyos_config_diff`, `vyos_config_history`, `vyos_show`, `vyos_traceroute`, `vyos_ping`, `vyos_interface_stats`, `vyos_system_resources`, `vyos_route_table`, `vyos_firewall_stats`, `vyos_bgp_summary`, `vyos_docs_search`, and `vyos_docs_read`.

## Tools

### Router Management

| Tool | Description |
|---|---|
| `vyos_info` | System info (no auth required) |
| `vyos_retrieve` | Read configuration at a path |
| `vyos_return_values` | Get multi-valued config node values |
| `vyos_exists` | Check if a config path exists |
| `vyos_config_diff` | Show what a commit revision changed (default: most recent) |
| `vyos_config_history` | List config revision history (number, timestamp, user, method) |
| `vyos_show` | Run operational show commands |
| `vyos_validate` | Validate config syntax (temporary apply with auto-rollback) |
| `vyos_configure` | Apply config with commit-confirm (safe default) |
| `vyos_confirm` | Confirm a pending commit-confirm |
| `vyos_save` | Save running config to disk |
| `vyos_load` | Load a configuration file with commit-confirm |
| `vyos_merge` | Merge config file or string into running config with commit-confirm |
| `vyos_generate` | Generate keys, certificates, etc. |
| `vyos_reset` | Reset operations |
| `vyos_reboot` | Reboot the router |
| `vyos_poweroff` | Power off the router |
| `vyos_image_add` | Add a system image from URL |
| `vyos_image_delete` | Delete a system image |

### Diagnostics

| Tool | Description |
|---|---|
| `vyos_traceroute` | Traceroute to a host (structured mtr report), optionally from a VRF |
| `vyos_ping` | Ping a host, optionally from a VRF (count 1-10; needs VyOS rolling 2026.08.18+) |
| `vyos_interface_stats` | Interface RX/TX counters, errors, and link state |
| `vyos_system_resources` | CPU, memory, storage, and uptime snapshot |
| `vyos_route_table` | Routing table (RIB) by family/protocol (`show ip route`) |
| `vyos_firewall_stats` | Firewall and NAT rule hit counters |
| `vyos_bgp_summary` | BGP neighbor summary (state, prefixes received) |

### Documentation

| Tool | Description |
|---|---|
| `vyos_docs_search` | Search VyOS docs by topic and page content (returns snippets) |
| `vyos_docs_read` | Read a specific documentation page |

Documentation is fetched live from the [vyos-documentation](https://github.com/vyos/vyos-documentation) repository, so it stays in sync with the latest VyOS releases. Results are cached for 1 hour.

## Safety

- Configuration changes (`vyos_configure`, `vyos_load`, `vyos_merge`) use `commit-confirm` by default -- changes auto-revert after 5 minutes unless confirmed with `vyos_confirm`
- VyOS reverts by **rebooting** unless `system config-management commit-confirm action reload` is set. Setting it is strongly recommended: without it, changes return a warning that the router will reboot unless confirmed, and `vyos_validate` refuses to run
- `vyos_configure` accepts a list of operations applied atomically in one commit-confirm -- batch related changes into a single call so they commit or roll back together
- If the router commits without arming a rollback (a VyOS version without API commit-confirm, or another commit-confirm still pending), the tool raises an error saying the changes were committed -- confirm or let a pending window expire before the next change
- Tools carry MCP read-only/destructive annotations so clients can prompt before changes; these are hints, not enforcement
- Destructive operations (`vyos_reboot`, `vyos_poweroff`, `vyos_image_delete`) include warning descriptions
- API keys are never logged or included in tool outputs
- Self-signed TLS certificates are accepted by default (common on VyOS)

## Development

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```

Dependencies are pinned in the committed `uv.lock`. Add `--locked` to `uv sync` to
fail rather than re-resolve when the lock is out of date with `pyproject.toml`, which
is how CI installs.

## License

MIT
