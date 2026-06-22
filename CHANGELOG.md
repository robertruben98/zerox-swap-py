# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-06-22

### Added

- Initial release.
- Synchronous `ZeroExClient` and asynchronous `AsyncZeroExClient` for the
  0x Swap API v2, backed by `httpx`.
- `get_price` and `get_quote` for both the Permit2 and AllowanceHolder routing
  flavours, selected via the `routing` argument.
- `get_chains` to discover supported chains.
- Pydantic v2 response models (`SwapResponse`, `Fees`, `Issues`, `Permit2`,
  `Route`, `TokenMetadata`, `Transaction`, `ChainsResponse`, ...) and a
  `SwapParams` request helper.
- Always sends the required `0x-version: v2` header, plus `0x-api-key` when an
  API key is configured.
- Automatic retry with exponential backoff on HTTP 429 (honouring
  `Retry-After`).
- Typed exception hierarchy: `ZeroExError`, `ZeroExAPIError`,
  `ZeroExRateLimitError`.
- `py.typed` marker for downstream type checking.

[Unreleased]: https://github.com/robertruben98/zerox-swap-py/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/robertruben98/zerox-swap-py/releases/tag/v0.1.0
