from unittest.mock import Mock

import pytest

from plover.machine.base import SerialStenotypeBase, ThreadedStenotypeBase


class MyMachine(ThreadedStenotypeBase):
    def run(self):
        raise RuntimeError("some unexpected error")


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
def test_update_machine_staten_on_unhandled_exception():
    machine = MyMachine()
    callback = Mock()
    machine.add_state_callback(callback)
    machine.start_capture()
    machine.join()
    callback.assert_called_with("disconnected")


def test_serial_packets_discard_incomplete_reads_by_default(caplog):
    machine = SerialStenotypeBase({})
    machine.serial_port = Mock()
    machine.serial_port.read.side_effect = [b"ab", b"", b"c", b"def"]

    assert next(machine._iter_packets(4)) == b"cdef"
    assert "discarding incomplete packet" in caplog.text
