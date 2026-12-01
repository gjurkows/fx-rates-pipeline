import pytest

from fx_rates_pipeline import main


def test_main_prints_greeting(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    captured = capsys.readouterr()
    assert captured.out == "Hello from fx-rates-pipeline!\n"
    assert captured.err == ""
