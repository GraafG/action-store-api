# Contributing to action-store

Thanks for your interest! This is a reverse-engineered API client, so contributions are especially welcome for keeping up with API changes.

## Development setup

```bash
git clone https://github.com/GraafG/action-store-api.git
cd action-store-api
pip install -e ".[dev,explorer]"
```

## Running tests

```bash
pytest
```

Tests are fully offline — they mock all HTTP calls. No Action account needed.

## Running lints

```bash
ruff check .
ruff format .
```

## Project structure

```
action_api/
├── __init__.py       # Package exports
├── client.py         # ActionClient — all API methods
├── exceptions.py     # Error hierarchy
└── queries.py        # GraphQL query strings
explorer.py           # Web-based GraphQL explorer (Flask)
examples/             # Usage examples
tests/                # Unit tests
```

## How to help

### API changes
Action updates their app regularly. If you notice a query stopped working:
1. Check the latest APK for updated GraphQL queries
2. Update the query in `queries.py`
3. Update the corresponding method in `client.py` if the response shape changed
4. Add/update tests

### New features
1. Extract the GraphQL query from the APK
2. Add the query string to `queries.py`
3. Add a method to `ActionClient` in `client.py`
4. Add the query to the explorer catalog in `explorer.py` (`api_queries()`)
5. Add tests
6. Update README

### Code style
- We use [ruff](https://docs.astral.sh/ruff/) for linting and formatting
- Target Python 3.10+
- All methods should unwrap GraphQL root keys (return the domain object, not the wrapper)
- Keep the test suite offline (mock HTTP calls)

## Pull requests

1. Fork and create a branch
2. Make your changes
3. Ensure `pytest` and `ruff check .` pass
4. Submit a PR with a clear description
