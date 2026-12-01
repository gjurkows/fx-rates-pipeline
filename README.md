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

The Python core (fetching, parsing, validation) is the same in both. Only the adapters at the edges change.
