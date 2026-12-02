# fx-rates-pipeline

Every working day, the Polish central bank (NBP) publishes table A: the average exchange rates of about 30 currencies against the złoty. This project collects that table automatically every weekday, keeps a copy of exactly what NBP sent, turns it into clean records in a database, and serves a currency's history over HTTP ("what was EUR from January to March?"). It runs fully on a laptop, and moves to AWS one part at a time: each part has a local version and an AWS version, chosen by configuration.

**Status:** work in progress. The local version comes first.

## How it works

```
1. Schedule  ──►  2. Fetch  ──►  3. Keep the raw file  ──►  4. Process  ──►  5. Serve
  (weekdays)      (call NBP)      (one JSON file per day)    (clean rates     (HTTP API:
                                                              into a DB)       history of
                                                                               one currency)
```

1. **Schedule:** the fetch starts at a fixed time each weekday, after NBP has published.
2. **Fetch:** download that day's table. On a holiday there is no table, and that's a normal result.
3. **Keep the raw file:** save the response exactly as received, one file per day, so any day can be reprocessed without downloading it again.
4. **Process:** parse the raw file into records (currency, date, rate as `Decimal`) and write them to the database. Processing the same file twice gives the same result.
5. **Serve:** `GET /rates/{code}?from=…&to=…` returns one currency's history.

## Local version and AWS version

| Piece | Local version | AWS version |
| --- | --- | --- |
| Start it every weekday | I run a command (or cron) | EventBridge Scheduler |
| Run the Python code | CLI commands | Lambda functions |
| Keep raw files | a folder, `data/raw/` | S3 bucket |
| Store clean rates | DynamoDB Local (Docker) | DynamoDB |
| Queue between fetch and process | none: the CLI runs process right after fetch | SQS, with a dead-letter queue |
| HTTP endpoint | a local HTTP server | API Gateway + Lambda |
| Logs | JSON lines in the terminal | CloudWatch Logs |
| Who may do what | not needed: everything runs as me | IAM roles and policies |
| Setting it up | `uv` and `docker compose` | Terraform |

The Python core (parsing, validation, the steps themselves) is the same in both. Only the adapters at the edges change.

## Project layout

Grouped by layer: the core in the middle, adapters at the edges, thin entry points on top. Files appear as each part is written; parts marked with a phase come later.

```
src/fx_rates_pipeline/
├── core/                       pure Python: standard library and Pydantic, no network, disk or AWS
│   ├── models.py               Rate: currency, date, rate (Decimal), table number
│   ├── ports.py                the Protocols: RatesSource, RawStore, RateRepository
│   ├── parsing.py              raw NBP JSON → list of Rate
│   ├── dates.py                "today in Warsaw", the raw key for a day
│   ├── validation.py           currency code and date range checks for the read API
│   └── use_cases.py            fetch_day, process_day, get_history
├── adapters/                   the edges: each one implements a port from core
│   ├── nbp_client.py           RatesSource: downloads one day's table A from NBP
│   ├── folder_raw_store.py     RawStore in a local folder, data/raw/
│   ├── s3_raw_store.py         RawStore in an S3 bucket (phase B1)
│   └── dynamodb_repository.py  RateRepository: DynamoDB Local and AWS, only the endpoint URL differs
├── entrypoints/                thin: read the input, call one use case, return the result
│   ├── cli.py                  fetch, process, backfill, serve
│   ├── local_server.py         the local read API (phase A3)
│   ├── lambda_fetch.py         fetch handler (phase B2)
│   ├── lambda_process.py       process handler, reads SQS batches (phase B4)
│   └── lambda_api.py           read API handler (phase B5)
├── config.py                   reads environment variables and builds the adapters
└── logging_setup.py            JSON log lines

tests/
├── fixtures/nbp/               real NBP responses saved once: a normal day, a holiday, a date range
├── core/                       unit tests: no network, no Docker
├── adapters/                   folder store in a temp dir, NBP client on saved responses, DynamoDB Local
└── entrypoints/                CLI commands and handlers called with sample events

compose.yaml                    DynamoDB Local in Docker (phase A2)
infra/                          Terraform (phase B6)
```

**Who may import what:**

- `core` imports only the standard library, Pydantic and other `core` modules. It never imports an adapter, boto3 or anything that touches the network or the disk.
- `adapters` import `core` (for `Rate`) and outside libraries such as boto3.
- `entrypoints` call the use cases and get their adapters from `config`.
- `config.py` is the only place that picks a concrete adapter, for example `RAW_STORE=folder` or `RAW_STORE=s3`.

The ports are `typing.Protocol` classes: an adapter fits a port just by having the right methods, without inheriting from anything (structural typing), and mypy checks that it fits. So the core can name its ports without knowing a single adapter.

## Raw file layout

Every NBP response is saved exactly as received, one file per day, under a key like this:

```
nbp/table-a/2026/12/2026-12-01.json
source/table/year/month/the day's file
```

Both versions use the same key. Locally it's a path under `data/raw/` (`data/raw/nbp/table-a/2026/12/2026-12-01.json`); on AWS it's the object key in the raw bucket. `raw_key(day)` in `core/dates.py` builds it, so nothing else puts keys together by hand.

Why this shape:

- **One fixed key per day.** Fetching the same day again overwrites the file instead of adding a copy, so a rerun is safe.
- **A month is one prefix.** `nbp/table-a/2026/12/` lists December: as a folder locally, and in S3 by key prefix (S3 has no real folders; a key is one string and `/` is just a character). Zero-padded months and days keep text order the same as date order.
- **A fixed prefix and suffix for the S3 trigger.** S3 event notifications filter only on a literal prefix and suffix, with no wildcards, so the process step triggers on `nbp/table-a/` plus `.json` and nothing else written to the bucket can start it. IAM permissions can be limited to the same prefix.
- **Every file names itself.** The date is in the file name too, so a copied or downloaded file still says what it is.
- **Room to grow.** Another NBP table or another source gets its own prefix (`nbp/table-b/`, ...) without moving existing files.
- **Safe characters only:** lowercase letters, digits, `-`, `/` and `.`, which work in S3 keys and in file paths on any system. Keys always use `/`; the folder adapter turns them into a path.

The key doesn't start with `raw/`: the local folder (`data/raw/`) and the AWS bucket (the raw bucket) already say that.

## Dependencies

| Package | Used for | Why |
| --- | --- | --- |
| [Pydantic](https://docs.pydantic.dev/) | the models and validation in `core` | declare a field's type and limits once and get a typed object or a clear list of errors; the same models shape the API responses |
| [httpx](https://www.python-httpx.org/) | the NBP client | a 5-second timeout by default, a 404 comes back as a normal response instead of an exception, and `MockTransport` lets tests answer with the saved fixtures |

Both are runtime dependencies, so they go into the Lambda zip: about 10 MB unzipped, far under Lambda's limits. Pydantic's core is compiled, so the zip needs its Linux build for the Lambda architecture, not the macOS one.

NBP sends rates with 4 decimal places (`2.7060`). Pydantic's own JSON parser reads numbers first and loses the trailing zero (`Decimal('2.706')`), so the parser loads the JSON with `json.loads(text, parse_float=Decimal)` and passes the result to Pydantic, which keeps `Decimal('2.7060')`.

Development tools (pytest, ruff, mypy, pre-commit) are in the `dev` dependency group. The local server's web framework will get its own group, so it never ends up in the Lambda zip.
