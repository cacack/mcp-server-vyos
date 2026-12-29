"""Tests for MCP server tool registration and tool handlers."""

import importlib
import sys
from unittest.mock import AsyncMock, patch

import pytest

from vyos_mcp.server import mcp

EXPECTED_TOOLS = [
    "vyos_info",
    "vyos_retrieve",
    "vyos_return_values",
    "vyos_exists",
    "vyos_config_diff",
    "vyos_config_history",
    "vyos_show",
    "vyos_traceroute",
    "vyos_ping",
    "vyos_interface_stats",
    "vyos_system_resources",
    "vyos_route_table",
    "vyos_firewall_stats",
    "vyos_bgp_summary",
    "vyos_validate",
    "vyos_configure",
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
    "vyos_docs_search",
    "vyos_docs_read",
]

READ_ONLY_TOOLS = [
    "vyos_info",
    "vyos_retrieve",
    "vyos_return_values",
    "vyos_exists",
    "vyos_config_diff",
    "vyos_config_history",
    "vyos_show",
    "vyos_traceroute",
    "vyos_ping",
    "vyos_interface_stats",
    "vyos_system_resources",
    "vyos_route_table",
    "vyos_firewall_stats",
    "vyos_bgp_summary",
    "vyos_docs_search",
    "vyos_docs_read",
]


async def test_all_tools_registered():
    """Verify all expected tools are registered with the MCP server."""
    tool_names = {t.name for t in await mcp.list_tools()}
    for name in EXPECTED_TOOLS:
        assert name in tool_names, f"Tool {name} not registered"


async def test_no_unexpected_tools():
    """Verify no extra tools are registered that we don't expect."""
    tool_names = {t.name for t in await mcp.list_tools()}
    expected = set(EXPECTED_TOOLS)
    unexpected = tool_names - expected
    assert not unexpected, f"Unexpected tools registered: {unexpected}"


async def test_tool_count():
    """Verify total tool count matches expectations."""
    assert len(await mcp.list_tools()) == 28


async def test_tool_annotations():
    """Read-only and mutating tools are labeled for MCP clients."""
    for tool in await mcp.list_tools():
        read_only = tool.name in READ_ONLY_TOOLS
        assert tool.annotations.read_only_hint is read_only, tool.name
        assert tool.annotations.destructive_hint is not read_only, tool.name


class TestToolHandlers:
    """Test that each tool handler calls the correct client method."""

    @pytest.fixture
    def mock_client(self):
        client = AsyncMock()
        client.info.return_value = {"version": "1.4"}
        client.retrieve.return_value = {"data": "config"}
        client.return_values.return_value = {"data": ["10.0.0.1/24"]}
        client.exists.return_value = {"data": True}
        client.config_diff.return_value = {"data": "diff output"}
        client.config_history.return_value = [
            {
                "revision": 0,
                "timestamp": "2026-05-04 02:02:02",
                "user": "root",
                "via": "cli",
                "comment": None,
            }
        ]
        client.show.return_value = {"data": "output"}
        client.traceroute.return_value = {"data": {"report": {}}}
        client.ping.return_value = {"data": "5 packets transmitted"}
        # Distinct values per arg so a handler that ignores `interface` fails.
        client.interface_stats.side_effect = lambda interface=None: (
            {"data": "all-ifaces"} if interface is None else {"data": "one-iface"}
        )
        client.system_resources.return_value = {
            "cpu": {"data": "cpu"},
            "memory": {"data": "mem"},
            "storage": {"data": "disk"},
            "uptime": {"data": "up"},
        }
        # Distinct value per arg so a handler that drops family/protocol fails.
        client.route_table.side_effect = lambda family="ip", protocol=None: {
            "data": f"{family}-route" + (f"-{protocol}" if protocol else "")
        }
        client.firewall_stats.return_value = {
            "firewall": {"data": "fw"},
            "nat_source": {"data": "snat"},
            "nat_destination": {"data": "dnat"},
        }
        client.bgp_summary.return_value = {"data": "bgp-summary"}
        client.validate.return_value = {"success": True}
        client.configure_confirm.return_value = {"success": True}
        client.confirm.return_value = {"success": True}
        client.save.return_value = {"success": True}
        client.generate.return_value = {"data": "key"}
        client.reset.return_value = {"success": True}
        client.load.return_value = {"success": True}
        client.merge.return_value = {"success": True}
        client.reboot.return_value = {"success": True}
        client.poweroff.return_value = {"success": True}
        client.image_add.return_value = {"success": True}
        client.image_delete.return_value = {"success": True}
        return client

    @pytest.fixture
    def mock_docs(self):
        docs = AsyncMock()
        docs.search.return_value = [{"path": "docs/firewall.rst", "title": "firewall"}]
        docs.read_page.return_value = "# Firewall\n\nContent here"
        return docs

    async def test_vyos_info(self, mock_client):
        from vyos_mcp.server import vyos_info

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_info()
        assert result == {"version": "1.4"}
        mock_client.info.assert_called_once()

    async def test_vyos_retrieve(self, mock_client):
        from vyos_mcp.server import vyos_retrieve

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_retrieve(["system", "host-name"])
        mock_client.retrieve.assert_called_once_with(["system", "host-name"])
        assert result == {"data": "config"}

    async def test_vyos_return_values(self, mock_client):
        from vyos_mcp.server import vyos_return_values

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_return_values(["interfaces", "eth0", "address"])
        mock_client.return_values.assert_called_once_with(
            ["interfaces", "eth0", "address"]
        )
        assert result == {"data": ["10.0.0.1/24"]}

    async def test_vyos_exists(self, mock_client):
        from vyos_mcp.server import vyos_exists

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_exists(["service", "https"])
        mock_client.exists.assert_called_once_with(["service", "https"])
        assert result == {"data": True}

    async def test_vyos_config_diff_default(self, mock_client):
        from vyos_mcp.server import vyos_config_diff

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_config_diff()
        mock_client.config_diff.assert_called_once_with(None)
        assert result == {"data": "diff output"}

    async def test_vyos_config_diff_with_rev(self, mock_client):
        from vyos_mcp.server import vyos_config_diff

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_config_diff(rev=3)
        mock_client.config_diff.assert_called_once_with(3)
        assert result == {"data": "diff output"}

    async def test_vyos_config_history(self, mock_client):
        from vyos_mcp.server import vyos_config_history

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_config_history()
        mock_client.config_history.assert_called_once()
        assert result == [
            {
                "revision": 0,
                "timestamp": "2026-05-04 02:02:02",
                "user": "root",
                "via": "cli",
                "comment": None,
            }
        ]

    async def test_vyos_show(self, mock_client):
        from vyos_mcp.server import vyos_show

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_show(["interfaces"])
        mock_client.show.assert_called_once_with(["interfaces"])
        assert result == {"data": "output"}

    async def test_vyos_traceroute(self, mock_client):
        from vyos_mcp.server import vyos_traceroute

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_traceroute("8.8.8.8")
        mock_client.traceroute.assert_called_once_with("8.8.8.8", None)
        assert result == {"data": {"report": {}}}

    async def test_vyos_traceroute_vrf(self, mock_client):
        from vyos_mcp.server import vyos_traceroute

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            await vyos_traceroute("8.8.8.8", vrf="mgmt")
        mock_client.traceroute.assert_called_once_with("8.8.8.8", "mgmt")

    async def test_vyos_ping(self, mock_client):
        from vyos_mcp.server import vyos_ping

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_ping("8.8.8.8", count=3, vrf="mgmt")
        mock_client.ping.assert_called_once_with("8.8.8.8", 3, "mgmt")
        assert result == {"data": "5 packets transmitted"}

    async def test_vyos_interface_stats_all(self, mock_client):
        from vyos_mcp.server import vyos_interface_stats

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_interface_stats()
        mock_client.interface_stats.assert_called_once_with(None)
        assert result == {"data": "all-ifaces"}

    async def test_vyos_interface_stats_one(self, mock_client):
        from vyos_mcp.server import vyos_interface_stats

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_interface_stats(["ethernet", "eth0"])
        mock_client.interface_stats.assert_called_once_with(["ethernet", "eth0"])
        assert result == {"data": "one-iface"}

    async def test_vyos_system_resources(self, mock_client):
        from vyos_mcp.server import vyos_system_resources

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_system_resources()
        mock_client.system_resources.assert_called_once()
        assert result == {
            "cpu": {"data": "cpu"},
            "memory": {"data": "mem"},
            "storage": {"data": "disk"},
            "uptime": {"data": "up"},
        }

    async def test_vyos_route_table_default(self, mock_client):
        from vyos_mcp.server import vyos_route_table

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_route_table()
        mock_client.route_table.assert_called_once_with("ip", None)
        assert result == {"data": "ip-route"}

    async def test_vyos_route_table_filtered(self, mock_client):
        from vyos_mcp.server import vyos_route_table

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_route_table("ipv6", "bgp")
        mock_client.route_table.assert_called_once_with("ipv6", "bgp")
        assert result == {"data": "ipv6-route-bgp"}

    async def test_vyos_firewall_stats(self, mock_client):
        from vyos_mcp.server import vyos_firewall_stats

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_firewall_stats()
        mock_client.firewall_stats.assert_called_once()
        assert result == {
            "firewall": {"data": "fw"},
            "nat_source": {"data": "snat"},
            "nat_destination": {"data": "dnat"},
        }

    async def test_vyos_bgp_summary(self, mock_client):
        from vyos_mcp.server import vyos_bgp_summary

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_bgp_summary()
        mock_client.bgp_summary.assert_called_once()
        assert result == {"data": "bgp-summary"}

    async def test_vyos_validate(self, mock_client):
        from vyos_mcp.server import vyos_validate

        cmds = [{"op": "set", "path": ["interfaces", "dummy", "dum0"]}]
        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_validate(cmds)
        mock_client.validate.assert_called_once_with(cmds)
        assert result == {"success": True}

    async def test_vyos_configure(self, mock_client):
        from vyos_mcp.server import vyos_configure

        cmds = [{"op": "set", "path": ["interfaces", "dummy", "dum0"]}]
        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_configure(cmds)
        mock_client.configure_confirm.assert_called_once_with(cmds)
        assert result == {"success": True}

    async def test_vyos_confirm(self, mock_client):
        from vyos_mcp.server import vyos_confirm

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_confirm()
        mock_client.confirm.assert_called_once()
        assert result == {"success": True}

    async def test_vyos_save(self, mock_client):
        from vyos_mcp.server import vyos_save

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_save()
        mock_client.save.assert_called_once()
        assert result == {"success": True}

    async def test_vyos_generate(self, mock_client):
        from vyos_mcp.server import vyos_generate

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_generate(["pki", "wireguard", "key-pair"])
        mock_client.generate.assert_called_once_with(["pki", "wireguard", "key-pair"])
        assert result == {"data": "key"}

    async def test_vyos_reset(self, mock_client):
        from vyos_mcp.server import vyos_reset

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_reset(["ip", "bgp", "192.0.2.11"])
        mock_client.reset.assert_called_once_with(["ip", "bgp", "192.0.2.11"])
        assert result == {"success": True}

    async def test_vyos_load(self, mock_client):
        from vyos_mcp.server import vyos_load

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_load("/config/test.config")
        mock_client.load.assert_called_once_with("/config/test.config")
        assert result == {"success": True}

    async def test_vyos_merge(self, mock_client):
        from vyos_mcp.server import vyos_merge

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_merge(file="/config/test.config")
        mock_client.merge.assert_called_once_with(
            file="/config/test.config", string=None
        )
        assert result == {"success": True}

    async def test_vyos_merge_string(self, mock_client):
        from vyos_mcp.server import vyos_merge

        cfg = 'interfaces { ethernet eth1 { description "test" } }'
        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_merge(string=cfg)
        mock_client.merge.assert_called_once_with(file=None, string=cfg)
        assert result == {"success": True}

    async def test_vyos_reboot(self, mock_client):
        from vyos_mcp.server import vyos_reboot

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_reboot()
        mock_client.reboot.assert_called_once()
        assert result == {"success": True}

    async def test_vyos_poweroff(self, mock_client):
        from vyos_mcp.server import vyos_poweroff

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_poweroff()
        mock_client.poweroff.assert_called_once()
        assert result == {"success": True}

    async def test_vyos_image_add(self, mock_client):
        from vyos_mcp.server import vyos_image_add

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_image_add("https://downloads.vyos.io/latest.iso")
        mock_client.image_add.assert_called_once_with(
            "https://downloads.vyos.io/latest.iso"
        )
        assert result == {"success": True}

    async def test_vyos_image_delete(self, mock_client):
        from vyos_mcp.server import vyos_image_delete

        with patch("vyos_mcp.server._get_client", return_value=mock_client):
            result = await vyos_image_delete("1.4-rolling-202102280559")
        mock_client.image_delete.assert_called_once_with("1.4-rolling-202102280559")
        assert result == {"success": True}

    async def test_vyos_docs_search(self, mock_docs):
        from vyos_mcp.server import vyos_docs_search

        with patch("vyos_mcp.server._docs_client", mock_docs):
            result = await vyos_docs_search("firewall", max_results=5)
        mock_docs.search.assert_called_once_with("firewall", 5)
        assert result == [{"path": "docs/firewall.rst", "title": "firewall"}]

    async def test_vyos_docs_read(self, mock_docs):
        from vyos_mcp.server import vyos_docs_read

        with patch("vyos_mcp.server._docs_client", mock_docs):
            result = await vyos_docs_read("docs/firewall.rst")
        mock_docs.read_page.assert_called_once_with("docs/firewall.rst")
        assert result == "# Firewall\n\nContent here"


class TestReadOnlyMode:
    """Test read-only mode tool filtering."""

    def _reload_server(self):
        """Reimport server module to re-run module-level code."""
        # Remove cached module so _apply_read_only() runs again
        sys.modules.pop("vyos_mcp.server", None)
        mod = importlib.import_module("vyos_mcp.server")
        return mod.mcp

    async def test_read_only_true(self, monkeypatch):
        monkeypatch.setenv("VYOS_READ_ONLY", "true")
        mcp_ro = self._reload_server()
        tool_names = {t.name for t in await mcp_ro.list_tools()}
        assert tool_names == set(READ_ONLY_TOOLS)

    async def test_read_only_one(self, monkeypatch):
        monkeypatch.setenv("VYOS_READ_ONLY", "1")
        mcp_ro = self._reload_server()
        tool_names = {t.name for t in await mcp_ro.list_tools()}
        assert tool_names == set(READ_ONLY_TOOLS)

    async def test_read_only_true_uppercase(self, monkeypatch):
        monkeypatch.setenv("VYOS_READ_ONLY", "TRUE")
        mcp_ro = self._reload_server()
        tool_names = {t.name for t in await mcp_ro.list_tools()}
        assert tool_names == set(READ_ONLY_TOOLS)

    async def test_read_only_false(self, monkeypatch):
        monkeypatch.setenv("VYOS_READ_ONLY", "false")
        mcp_ro = self._reload_server()
        tool_names = {t.name for t in await mcp_ro.list_tools()}
        assert tool_names == set(EXPECTED_TOOLS)

    async def test_read_only_unset(self, monkeypatch):
        monkeypatch.delenv("VYOS_READ_ONLY", raising=False)
        mcp_ro = self._reload_server()
        tool_names = {t.name for t in await mcp_ro.list_tools()}
        assert tool_names == set(EXPECTED_TOOLS)

    async def test_read_only_tool_count(self, monkeypatch):
        monkeypatch.setenv("VYOS_READ_ONLY", "true")
        mcp_ro = self._reload_server()
        assert len(await mcp_ro.list_tools()) == 16


class TestToolErrors:
    """Client errors must reach the model with their text.

    MCPServer replaces any exception that isn't a ToolError with a generic
    "Error executing tool <name>"; the model sees str() of what call_tool raises.
    """

    @pytest.fixture
    def server(self, monkeypatch):
        # A fresh module: TestReadOnlyMode reloads it, leaving a stale `mcp`.
        monkeypatch.delenv("VYOS_READ_ONLY", raising=False)
        sys.modules.pop("vyos_mcp.server", None)
        return importlib.import_module("vyos_mcp.server")

    async def _call_configure(self, server, error):
        client = AsyncMock()
        client.configure_confirm.side_effect = error
        with patch.object(server, "_get_client", return_value=client):
            await server.mcp.call_tool("vyos_configure", {"commands": [{"op": "set"}]})

    @pytest.mark.parametrize(
        ("error", "text"),
        [
            (RuntimeError("Changes were committed PERMANENTLY"), "PERMANENTLY"),
            (TimeoutError("VyOS API /configure did not respond within 30s"), "30s"),
            (ValueError("commands must be a non-empty list"), "non-empty"),
        ],
    )
    async def test_client_error_text_reaches_model(self, server, error, text):
        from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError

        with pytest.raises(ToolError) as exc_info:
            await self._call_configure(server, error)
        assert not isinstance(exc_info.value, UnexpectedToolError)
        assert text in str(exc_info.value)

    async def test_unexpected_error_stays_generic(self, server):
        from mcp.server.mcpserver.exceptions import UnexpectedToolError

        with pytest.raises(UnexpectedToolError) as exc_info:
            await self._call_configure(server, KeyError("internal detail"))
        assert "internal detail" not in str(exc_info.value)

    async def test_tool_schema_unchanged_by_wrapper(self, server):
        tools = {t.name: t for t in await server.mcp.list_tools()}
        assert tools["vyos_configure"].input_schema["required"] == ["commands"]
        assert "commit-confirm" in tools["vyos_configure"].description
