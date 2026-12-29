"""Tests for VyOS documentation client."""

import time
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from vyos_mcp.docs import CacheEntry, DocsClient


class TestCacheEntry:
    def test_valid_entry(self):
        client = DocsClient()
        entry = CacheEntry(data="test", expires_at=time.monotonic() + 100)
        assert client._is_valid(entry) is True

    def test_expired_entry(self):
        client = DocsClient()
        entry = CacheEntry(data="test", expires_at=time.monotonic() - 1)
        assert client._is_valid(entry) is False

    def test_none_entry(self):
        client = DocsClient()
        assert client._is_valid(None) is False


class TestDocTitle:
    def test_strips_md_extension(self):
        assert (
            DocsClient._doc_title("docs/configuration/firewall/groups.md")
            == "configuration/firewall/groups"
        )

    def test_strips_rst_extension(self):
        assert DocsClient._doc_title("docs/legacy/page.rst") == "legacy/page"

    def test_keeps_unknown_extension(self):
        assert DocsClient._doc_title("docs/Makefile") == "Makefile"


# Representative page content keyed by doc path. "groups" appears only in
# the firewall groups page and "hairpin" only in nat44, so content-based
# ranking is observable in tests.
PAGE_CONTENT = {
    "docs/configuration/firewall/groups.md": (
        "Firewall Groups\n===============\n\nFirewall groups let you define "
        "reusable network, port, and interface groups for firewall rules."
    ),
    "docs/configuration/firewall/index.md": (
        "Firewall\n========\n\nConfigure stateful firewall rules and policies."
    ),
    "docs/configuration/firewall/ipv4.md": (
        "IPv4 Firewall\n=============\n\nIPv4 firewall ruleset configuration."
    ),
    "docs/configuration/firewall/ipv6.md": (
        "IPv6 Firewall\n=============\n\nIPv6 firewall ruleset configuration."
    ),
    "docs/configuration/firewall/zone.md": (
        "Zone-based Firewall\n===================\n\nZone policy firewall config."
    ),
    "docs/configuration/nat/index.md": (
        "NAT\n===\n\nNetwork address translation overview and configuration."
    ),
    "docs/configuration/nat/nat44.md": (
        "NAT44\n=====\n\nSource and destination NAT for IPv4. Supports hairpin "
        "NAT so internal hosts can reach internal services via the public address."
    ),
    "docs/configuration/nat/nat66.md": (
        "NAT66\n=====\n\nIPv6-to-IPv6 network prefix translation configuration."
    ),
    "docs/configuration/interfaces/bonding.md": (
        "Bonding\n=======\n\nLink aggregation / bonding interface configuration."
    ),
    "docs/configuration/interfaces/ethernet.md": (
        "Ethernet\n========\n\nEthernet interface configuration."
    ),
    "docs/automation/vyos-api.md": (
        "VyOS API\n========\n\nThe HTTP API for automation and config management."
    ),
    "docs/configexamples/firewall.md": (
        "Firewall Example\n================\n\nA worked firewall config example."
    ),
}


class TestSearch:
    @pytest.fixture
    def client_with_tree(self):
        """DocsClient with pre-populated tree and page caches (no network)."""
        client = DocsClient()
        now = time.monotonic()
        client._tree_cache = CacheEntry(
            data=list(PAGE_CONTENT),
            expires_at=now + 3600,
        )
        client._page_cache = {
            path: CacheEntry(data=content, expires_at=now + 3600)
            for path, content in PAGE_CONTENT.items()
        }
        return client

    async def test_single_term(self, client_with_tree):
        results = await client_with_tree.search("firewall")
        assert len(results) > 0
        # New contract: each result matches the query in its path or its
        # body (not necessarily the title), and carries the uniform shape.
        for r in results:
            assert {"path", "title", "snippet"} <= r.keys()
            assert "firewall" in r["path"].lower() or (
                r["snippet"] is not None and "firewall" in r["snippet"].lower()
            )

    async def test_multi_term_ranking(self, client_with_tree):
        results = await client_with_tree.search("firewall groups")
        # "firewall/groups" should rank first (matches both terms)
        assert results[0]["path"] == "docs/configuration/firewall/groups.md"

    async def test_no_matches(self, client_with_tree):
        results = await client_with_tree.search("nonexistent_topic_xyz")
        assert results == []

    async def test_empty_query(self, client_with_tree):
        assert await client_with_tree.search("") == []
        assert await client_with_tree.search("   ") == []

    async def test_max_results(self, client_with_tree):
        results = await client_with_tree.search("configuration", max_results=3)
        assert len(results) <= 3

    async def test_result_format(self, client_with_tree):
        results = await client_with_tree.search("nat")
        assert len(results) > 0
        for r in results:
            assert "path" in r
            assert "title" in r
            assert r["path"].startswith("docs/")
            assert r["path"].endswith(".md")
            assert not r["title"].startswith("docs/")
            assert not r["title"].endswith(".md")

    async def test_snippet_included(self, client_with_tree):
        results = await client_with_tree.search("firewall groups")
        groups = next(r for r in results if r["path"].endswith("firewall/groups.md"))
        assert "snippet" in groups
        assert "groups" in groups["snippet"].lower()

    async def test_content_reranks(self, client_with_tree):
        # Both nat pages match "nat" by path, but only nat44 mentions
        # "hairpin" in its body, so content scoring lifts it to the top.
        results = await client_with_tree.search("nat hairpin")
        assert results[0]["path"] == "docs/configuration/nat/nat44.md"

    async def test_no_match_skips_fetch(self, client_with_tree):
        # Zero path matches must return [] without fetching any page.
        with patch.object(
            client_with_tree, "_fetch_page", side_effect=AssertionError("fetched")
        ):
            results = await client_with_tree.search("nonexistent_topic_xyz")
        assert results == []

    async def test_fetch_failure_graceful(self, client_with_tree):
        async def flaky(client, path):
            if path.endswith("firewall/groups.md"):
                raise RuntimeError("boom")
            return PAGE_CONTENT[path]

        with patch.object(client_with_tree, "_fetch_page", new=flaky):
            results = await client_with_tree.search("firewall")

        by_path = {r["path"]: r for r in results}
        # The failed page is still present as a path-only match, snippet None.
        groups = by_path.get("docs/configuration/firewall/groups.md")
        assert groups is not None
        assert groups["snippet"] is None
        # A page that fetched cleanly still gets a snippet.
        index = by_path.get("docs/configuration/firewall/index.md")
        assert index is not None and index["snippet"] is not None


class TestGetTree:
    """Test get_tree fetches and caches the file list from GitHub."""

    async def test_fetches_from_github(self):
        client = DocsClient()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "tree": [
                {"path": "docs/configuration/firewall/groups.md", "type": "blob"},
                {"path": "docs/configuration/nat/index.md", "type": "blob"},
                {"path": "docs/legacy-page.rst", "type": "blob"},
                {
                    "path": "docs/_rst_legacy/configuration/firewall/groups.rst",
                    "type": "blob",
                },
                {"path": "docs/Makefile", "type": "blob"},
                {"path": "src/something.py", "type": "blob"},
            ]
        }
        mock_response.raise_for_status = lambda: None

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            paths = await client.get_tree()

        assert paths == [
            "docs/configuration/firewall/groups.md",
            "docs/configuration/nat/index.md",
            "docs/legacy-page.rst",
        ]

    async def test_uses_cache_on_second_call(self):
        client = DocsClient()
        client._tree_cache = CacheEntry(
            data=["docs/cached.md"],
            expires_at=time.monotonic() + 3600,
        )

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            paths = await client.get_tree()
            mock_cls.assert_not_called()

        assert paths == ["docs/cached.md"]

    async def test_uses_branch_from_env(self, monkeypatch):
        monkeypatch.setenv("VYOS_DOCS_BRANCH", "sagitta")
        client = DocsClient()
        assert client.branch == "sagitta"

        mock_response = MagicMock()
        mock_response.json.return_value = {"tree": []}
        mock_response.raise_for_status = lambda: None

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            await client.get_tree()

        mock_http.get.assert_called_once_with(
            "https://api.github.com/repos/vyos/vyos-documentation/"
            "git/trees/sagitta?recursive=1"
        )

    def test_default_branch(self, monkeypatch):
        monkeypatch.delenv("VYOS_DOCS_BRANCH", raising=False)
        assert DocsClient().branch == "rolling"

    async def test_http_error_includes_branch(self):
        client = DocsClient(branch="missing")
        request = httpx.Request("GET", "https://api.github.com/test")
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404", request=request, response=httpx.Response(404, request=request)
        )

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            with pytest.raises(RuntimeError, match="branch 'missing'.*HTTP 404"):
                await client.get_tree()


class TestReadPage:
    @pytest.mark.parametrize(
        "path",
        [
            "docs/../../../../evil/repo/main/page.md",
            "../../../evil/repo/main/page.md",
            "docs/%2e%2e/%2e%2e/page.md",
            "docs/..\\..\\page.md",
            "docs/index.md?x=.md",
            "docs/index.md#x.md",
            "docs/index.md\n",
            "/docs/index.md",
            "https://evil.example/docs/index.md",
            "README.md",
            "docs/conf.py",
            "",
        ],
    )
    async def test_rejects_path_outside_docs(self, path):
        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            with pytest.raises(ValueError, match="Invalid docs path"):
                await DocsClient().read_page(path)
            mock_cls.assert_not_called()

    """Test read_page fetches and caches doc content."""

    async def test_fetches_page(self):
        client = DocsClient()
        mock_response = MagicMock()
        mock_response.text = "Firewall Groups\n===============\n\nContent."
        mock_response.raise_for_status = lambda: None

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            content = await client.read_page("docs/configuration/firewall/groups.md")

        assert content == "Firewall Groups\n===============\n\nContent."
        assert "docs/configuration/firewall/groups.md" in client._page_cache

    async def test_fetch_uses_branch_in_url(self):
        client = DocsClient(branch="sagitta")
        mock_response = MagicMock()
        mock_response.text = "Content."
        mock_response.raise_for_status = lambda: None

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            await client.read_page("docs/configuration/firewall/groups.md")

        mock_http.get.assert_called_once_with(
            "https://raw.githubusercontent.com/vyos/vyos-documentation/"
            "sagitta/docs/configuration/firewall/groups.md"
        )

    async def test_uses_cache_on_second_call(self):
        client = DocsClient()
        path = "docs/cached.md"
        client._page_cache[path] = CacheEntry(
            data="cached content",
            expires_at=time.monotonic() + 3600,
        )

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            content = await client.read_page(path)
            mock_cls.assert_not_called()

        assert content == "cached content"

    async def test_http_error_includes_path(self):
        client = DocsClient()
        request = httpx.Request("GET", "https://raw.githubusercontent.com/test")
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404", request=request, response=httpx.Response(404, request=request)
        )

        with patch("vyos_mcp.docs.httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get.return_value = mock_response
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_http
            mock_cls.return_value = mock_ctx

            with pytest.raises(RuntimeError, match="page 'docs/nope.md'.*HTTP 404"):
                await client.read_page("docs/nope.md")
