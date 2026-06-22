# Contributing

Thanks for your interest in improving `zerox-swap-py`.

## Development setup

```bash
git clone https://github.com/robertruben98/zerox-swap-py.git
cd zerox-swap-py
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## Checks

All of these must pass before a pull request can be merged; CI runs them on
Python 3.9 through 3.13.

```bash
ruff check .      # lint
mypy              # strict type checking (targets 3.10)
pytest -q         # tests (live integration tests deselected by default)
```

## Tests

- Unit tests mock all HTTP traffic with [`respx`](https://lundberg.github.io/respx/);
  they never hit the network and require no API key.
- Live integration tests are marked `integration` and deselected by default.
  Running them requires a real API key:

  ```bash
  export ZEROX_API_KEY=your_key
  pytest -m integration
  ```

  They skip automatically when `ZEROX_API_KEY` is unset.

## Conventions

- Follow Test-Driven Development: write a failing test first, then the minimal
  code to make it pass.
- Public classes, methods, and model fields carry Google-style docstrings and
  `Field(description=...)`.
- The runtime supports Python 3.9, so use `typing.Optional`/`typing.Union`
  rather than the PEP 604 `X | None` syntax in evaluated annotations.

## Pull requests

Keep commits focused. Update `CHANGELOG.md` under `[Unreleased]` for any
user-visible change.
