from unittest.mock import Mock

import pytest

from plover import log
from plover.machine.base import STATE_RUNNING
from plover.machine.procat import ProCat

S = bytes.fromhex("20 00 00 ff")
T = bytes.fromhex("10 00 00 ff")
BAD_HEADER = bytes.fromhex("80 00 00 ff")
BAD_TERMINATOR = bytes.fromhex("20 00 00 00")
# Observed when writing S- on a Stylus with mismatched receive polarity.
BAD_S = bytes.fromhex("fb ff 01 00")


@pytest.mark.parametrize(
    "packets, expected_strokes, warning_count",
    [
        ([S, T], [["S-"], ["T-"]], 0),
        ([BAD_HEADER, BAD_TERMINATOR, S, BAD_S, BAD_S], [["S-"]], 0),
        ([BAD_HEADER, BAD_TERMINATOR, BAD_S], [], 1),
        ([BAD_S] * 10 + [S], [["S-"]], 1),
        ([BAD_S] * 3 + [S] + [BAD_S] * 3 + [T], [["S-"], ["T-"]], 2),
    ],
)
def test_procat_invalid_packets(packets, expected_strokes, warning_count, caplog):
    machine = ProCat({})
    machine._iter_packets = Mock(return_value=packets)
    strokes = []
    machine.add_stroke_callback(strokes.append)

    machine.run()

    assert machine.state == STATE_RUNNING
    assert strokes == expected_strokes
    warnings = [r for r in caplog.records if r.levelno >= log.WARNING]
    assert len(warnings) == warning_count
    for record in warnings:
        message = record.getMessage()
        assert "ProCAT" in message
        assert "baud rate" in message
        assert "RXD" in message
