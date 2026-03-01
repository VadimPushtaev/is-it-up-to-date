from __future__ import annotations

import pytest

from is_it_up_to_date.cli import main


def test_cli_help_includes_config_argument(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])

    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "--config" in captured.out
