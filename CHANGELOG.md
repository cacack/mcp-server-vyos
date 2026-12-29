# Changelog

## [0.7.0](https://github.com/cacack/mcp-server-vyos/compare/v0.6.0...v0.7.0) (2026-12-29)


### Features

* **server:** annotate tools as read-only or destructive ([c479c8f](https://github.com/cacack/mcp-server-vyos/commit/c479c8f92547e622d69eb4fe91e05c76ffee6e1b))


### Bug Fixes

* **client:** handle no-change commits and reboot-mode rollback ([39fa516](https://github.com/cacack/mcp-server-vyos/commit/39fa516a18cb10d117d9d0d664dfc0d0234b418c))
* **client:** reject remote URLs in config load and merge ([5fece63](https://github.com/cacack/mcp-server-vyos/commit/5fece634c7a435d21b3f01b50987175e114f2de2))
* **client:** use commit-confirm for config load and merge ([b1341d5](https://github.com/cacack/mcp-server-vyos/commit/b1341d5255f572dbc088e48a8927fa01ce85f580))
* **docs:** reject docs paths outside the VyOS docs tree ([5e65f76](https://github.com/cacack/mcp-server-vyos/commit/5e65f763d059b2f5b012c89d43388053ac6ec7a8))
* **docs:** use rolling branch and Markdown pages ([498d43b](https://github.com/cacack/mcp-server-vyos/commit/498d43bca0e5feadae68b077dfc59caaf0b91f68))

## [0.6.0](https://github.com/cacack/mcp-server-vyos/compare/v0.5.1...v0.6.0) (2026-10-05)


### Features

* add vyos_ping tool for the /ping REST endpoint ([15f5ddd](https://github.com/cacack/mcp-server-vyos/commit/15f5ddde2608cf4c1b86ce9cda6dad4756c953ae))


### Bug Fixes

* diff config revisions client-side so vyos_config_diff stops 400ing ([323d6e8](https://github.com/cacack/mcp-server-vyos/commit/323d6e8237f2fce868c50c08ca8c4cdfa5d05492)), closes [#47](https://github.com/cacack/mcp-server-vyos/issues/47)

## [0.5.1](https://github.com/cacack/mcp-server-vyos/compare/v0.5.0...v0.5.1) (2026-10-04)


### Bug Fixes

* wait for image_add to finish and surface client errors to the model ([cd7164d](https://github.com/cacack/mcp-server-vyos/commit/cd7164dc61264e24503d82862fb9a03495d70b0e)), closes [#41](https://github.com/cacack/mcp-server-vyos/issues/41)

## [0.5.0](https://github.com/cacack/mcp-server-vyos/compare/v0.4.1...v0.5.0) (2026-10-03)


### Features

* migrate to mcp 2.x and lift the &lt;2 cap ([dc7ae39](https://github.com/cacack/mcp-server-vyos/commit/dc7ae396b73412fe038a9be6b485b518711e7a51)), closes [#70](https://github.com/cacack/mcp-server-vyos/issues/70)


### Bug Fixes

* arm commit-confirm by sending confirm_time top-level ([15a1d8a](https://github.com/cacack/mcp-server-vyos/commit/15a1d8a10d81bf3c9155c936dbf98dd3718d8da0)), closes [#46](https://github.com/cacack/mcp-server-vyos/issues/46)
* keep __version__ in sync with releases ([5a4584c](https://github.com/cacack/mcp-server-vyos/commit/5a4584c8a333218b9436f41a3754fefba5e6649f)), closes [#81](https://github.com/cacack/mcp-server-vyos/issues/81)


### Documentation

* use uv for installation and updating ([645889d](https://github.com/cacack/mcp-server-vyos/commit/645889d52e535e58644e42d963720bc951fa8c4d))

## [0.4.1](https://github.com/cacack/mcp-server-vyos/compare/v0.4.0...v0.4.1) (2026-09-08)


### Bug Fixes

* **deps:** cap mcp below 2.0 ([a4096ca](https://github.com/cacack/mcp-server-vyos/commit/a4096cae292c504847acf9ebbd1aed193b208116))


### Documentation

* document merge convention to prevent changelog duplication ([7a5ced2](https://github.com/cacack/mcp-server-vyos/commit/7a5ced284df875844133022eb46de92f88e6d822)), closes [#43](https://github.com/cacack/mcp-server-vyos/issues/43)

## [0.4.0](https://github.com/cacack/mcp-server-vyos/compare/v0.3.0...v0.4.0) (2026-06-29)


### Features

* **docs:** full-text content search with snippets for vyos_docs_search ([e6fc378](https://github.com/cacack/mcp-server-vyos/commit/e6fc37898c775a82939a87d0600d633b42b8d7dc))
* **docs:** full-text content search with snippets for vyos_docs_search ([f1bb98e](https://github.com/cacack/mcp-server-vyos/commit/f1bb98e4e2651252a8cfc70fe5b23edbbd1dc340))
* **server:** add routing, firewall, and BGP visibility tools ([f96436e](https://github.com/cacack/mcp-server-vyos/commit/f96436e397a1e6cff0f40e1e8228d30a4ebf2d8e))
* **server:** add routing, firewall, and BGP visibility tools ([f80d719](https://github.com/cacack/mcp-server-vyos/commit/f80d71914ae5f5fde7fb1bf8a615053b258f82e4))


### Documentation

* **server:** make batching explicit in vyos_configure ([aa990db](https://github.com/cacack/mcp-server-vyos/commit/aa990dbdc587fb136a15e1cc0ed8c0339c907758))
* **server:** make batching explicit in vyos_configure ([085ca40](https://github.com/cacack/mcp-server-vyos/commit/085ca4017d1bd39a86a4d79628892b6b322c4589))

## [0.3.0](https://github.com/cacack/mcp-server-vyos/compare/v0.2.0...v0.3.0) (2026-06-27)


### Features

* add vyos_config_history tool ([59f88e6](https://github.com/cacack/mcp-server-vyos/commit/59f88e6c71a9d1d2541e2105085003a829e0d611))
* **server:** add operational diagnostics tools ([b343832](https://github.com/cacack/mcp-server-vyos/commit/b3438325cb2e807874a1b1f9e155dcbf018f3674))
* **server:** add operational diagnostics tools ([f8cfe8d](https://github.com/cacack/mcp-server-vyos/commit/f8cfe8d343b51841122c402de8905675ad15e2af))
* **server:** add vyos_config_history tool ([b95866a](https://github.com/cacack/mcp-server-vyos/commit/b95866a197278b663a9d51430c8b7c2094550d67)), closes [#10](https://github.com/cacack/mcp-server-vyos/issues/10)

## [0.2.0](https://github.com/cacack/mcp-server-vyos/compare/v0.1.0...v0.2.0) (2026-04-04)


### Features

* add config diff/preview tool ([2e186e1](https://github.com/cacack/mcp-server-vyos/commit/2e186e19723a13b19121ff820a510838e9c70303))
* add config diff/preview tool ([0b2bc10](https://github.com/cacack/mcp-server-vyos/commit/0b2bc105c38584f05896cbd933e1ad14570882c2))
* add config validation tool ([3ddc930](https://github.com/cacack/mcp-server-vyos/commit/3ddc9304b3ea3fa264eb63bd77cfc038c0ea840c))
* add config validation tool with auto-rollback ([76df40c](https://github.com/cacack/mcp-server-vyos/commit/76df40c42a088170e1eab97668f33fcfaef2eed8))
* add read-only mode ([f586c42](https://github.com/cacack/mcp-server-vyos/commit/f586c4248417feeb17fe6a4f2b59c341dd67d31b))
* add read-only mode via VYOS_READ_ONLY env var ([b34b07c](https://github.com/cacack/mcp-server-vyos/commit/b34b07c55577b5b71e1ffce8db6ef094de4b9b1c))
* expand test suite, add coverage, update action SHAs ([7a2e2cb](https://github.com/cacack/mcp-server-vyos/commit/7a2e2cb163adbd76cbe38e970df09a3921afbc3c))


### Documentation

* add badges to README ([d7f5332](https://github.com/cacack/mcp-server-vyos/commit/d7f5332c262764ade471552dfc5733796446cf71))
* add CI, coverage, PyPI, and license badges to README ([933471e](https://github.com/cacack/mcp-server-vyos/commit/933471e18ad4b02ab4af63fd4a27bf8afa7b4631))

## 0.1.0 (2026-03-31)


### Features

* add CI pipeline and fix API quirks ([3b320e9](https://github.com/cacack/mcp-server-vyos/commit/3b320e9c25dc3010e953da8ece1683155a66afb0))
* add GitHub Actions CI and fix API quirks from router testing ([4ce3100](https://github.com/cacack/mcp-server-vyos/commit/4ce3100d55e19b80b1846dd9c3ab5583dd79b8e4))
* add release-please, PyPI publishing, rename to mcp-server-vyos ([77e2022](https://github.com/cacack/mcp-server-vyos/commit/77e20228ef2707560c9d6478260c3edf4e781e11))
* add release-please, PyPI publishing, rename to mcp-server-vyos ([f1cefa9](https://github.com/cacack/mcp-server-vyos/commit/f1cefa9ec9dfcb4cf3ade8083d4e746e2ddb5676))
* initial scaffold with full VyOS API coverage and docs tools ([2a133db](https://github.com/cacack/mcp-server-vyos/commit/2a133db8c71dd7ac01b5efd8ba7827abe6c810c9))
