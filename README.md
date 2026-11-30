# ohtuvarasto

[![CI](https://github.com/chemilia/ohtuvarasto/actions/workflows/main.yml/badge.svg?branch=main)](https://github.com/chemilia/ohtuvarasto/actions/workflows/main.yml)
[![codecov](https://codecov.io/github/chemilia/ohtuvarasto/graph/badge.svg?token=PQGCKN4MV4)](https://codecov.io/github/chemilia/ohtuvarasto)

## Running the web application

Install the project dependencies with `uv sync`, then start the application with:

```sh
uv run flask --app src.app:app run
```

The application stores warehouse data in `instance/warehouse.sqlite3`.
