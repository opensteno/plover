from unittest.mock import Mock

import pytest

from plover import log
from plover.machine.base import STATE_RUNNING
from plover.machine.procat import ProCat

S = bytes.fromhex("20 00 00 ff")
T = bytes.fromhex("10 00 00 ff")
BAD_HEADER = bytes.fromhex("80 00 00 ff")
BAD_TERMINATOR = bytes.fromhex("20 00 00 00")
# Stylus with mismatched receive polarity, via a Coolgear USBG-232.
BAD_S = bytes.fromhex("fb ff 01 00")
# The same writer via an IOGEAR GUC232A sent only three bytes per tap.
FIRST_SHORT_S = bytes.fromhex("00 fb ff")
SHORT_S = bytes.fromhex("01 fb ff")
SHORT_T = bytes.fromhex("01 f7 ff")


@pytest.mark.parametrize(
    "reads, expected_strokes, warning_count",
    [
        ([S, T], [["S-"], ["T-"]], 0),
        ([BAD_HEADER, BAD_TERMINATOR, S, BAD_S, BAD_S], [["S-"]], 0),
        ([BAD_HEADER, BAD_TERMINATOR, BAD_S], [], 1),
        ([BAD_S] * 10 + [S], [["S-"]], 1),
        ([BAD_S] * 3 + [S] + [BAD_S] * 3 + [T], [["S-"], ["T-"]], 2),
        # An empty read is a timeout. Silence alone is harmless, and short
        # reads that complete a stroke before timeout are normal.
        ([b""] * 4 + [S[:1], S[1:2], S[2:3], S[3:], T], [["S-"], ["T-"]], 0),
        ([FIRST_SHORT_S, b"", SHORT_S, b"", S, SHORT_T, b"", T], [["S-"], ["T-"]], 0),
        ([FIRST_SHORT_S, b"", SHORT_S, b"", SHORT_T, b""], [], 1),
        ([SHORT_S, b""] * 6 + [S] + [SHORT_T, b""] * 3 + [T], [["S-"], ["T-"]], 2),
        ([BAD_S, SHORT_S, b"", BAD_HEADER, SHORT_T, b"", S], [["S-"]], 1),
        # Stopping capture mid-packet is not a third failure.
        ([BAD_S, BAD_S, SHORT_T], [], 0),
    ],
)
def test_procat_invalid_packets(reads, expected_strokes, warning_count, caplog):
    machine = ProCat({})
    chunks = iter(reads)

    def read(size):
        chunk = next(chunks, None)
        if chunk is None:
            machine.finished.set()
            return b""
        assert len(chunk) <= size
        return chunk

    machine.serial_port = Mock(read=read)
    strokes = []
    machine.add_stroke_callback(strokes.append)

    machine.run()

    assert machine.state == STATE_RUNNING
    assert strokes == expected_strokes
    warnings = [r for r in caplog.records if r.levelno >= log.WARNING]
    assert len(warnings) == warning_count
    for record in warnings:
        assert record.levelno == log.WARNING
        message = record.getMessage()
        assert "ProCAT" in message
        assert "baud rate" in message
        assert "RXD" in message
