import os
import sys
from argparse import ArgumentParser
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from logging import INFO, basicConfig

from fx_rates_pipeline.config import build_rates_source, build_raw_store, load_settings
from fx_rates_pipeline.core.dates import warsaw_today
from fx_rates_pipeline.core.ports import RatesSource
from fx_rates_pipeline.core.use_cases import fetch_day


def build_parser() -> ArgumentParser:
    """Describe the command line: the commands and the options each one takes.

    Parsing errors and --help make the parser raise SystemExit (code 2 for an
    error, 0 for help). --date has no default on purpose: None means "not
    given", and run() decides what that means, because a default here would
    read the real clock.
    """
    parser = ArgumentParser(prog="fx-rates-pipeline")

    commands = parser.add_subparsers(dest="command", required=True)

    fetch = commands.add_parser("fetch")
    fetch.add_argument(
        "--date",
        type=date.fromisoformat,
        help="day to fetch, YYYY-MM-DD (default: today in Warsaw)",
    )

    return parser


def run(
    argv: Sequence[str], env: Mapping[str, str], source: RatesSource, now: datetime
) -> int:
    """Run one command with everything from outside passed in; return the exit code.

    `argv` is the command line without the program name, `env` the environment
    variables, `source` where tables come from, and `now` the current time
    (with a time zone), which gives today in Warsaw: the default day, and the
    latest day --date may name. Tests pass a list, a dict, a fake source and
    a fixed time; main() passes the real ones.

    Prints the result to stdout and returns 0, also on a day with no data.
    Bad arguments, including a future --date, raise SystemExit(2) before
    anything is fetched (NBP answers future dates with an error, not "no
    data"). Errors from the source are not caught.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    today = warsaw_today(now)

    day: date = args.date if args.date is not None else today
    if day > today:
        parser.error(f"--date {day} is in the future (today in Warsaw is {today})")

    store = build_raw_store(load_settings(env))

    key = fetch_day(day, source, store)
    if key is None:
        print(f"no data for {day}")
    else:
        print(f"saved {key}")

    return 0


def main() -> int:
    """The fx-rates-pipeline command: run() with the real outside world.

    Passes in sys.argv, os.environ, the NBP client and the current time; the
    only function here that touches them. Logs go to stderr at INFO, and the
    returned value becomes the process's exit code.
    """
    basicConfig(level=INFO)

    return run(
        argv=sys.argv[1:],
        env=os.environ,
        source=build_rates_source(),
        now=datetime.now(UTC),
    )
