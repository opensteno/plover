from unittest import mock

import pytest

evdev = pytest.importorskip("evdev")
pytest.importorskip("xkbcommon")

from evdev import ecodes as e

from plover.oslayer.linux import keyboardcontrol_uinput as ku


def _make_device(name="USB Keyboard", phys="usb-0000", keys=None):
    dev = mock.MagicMock()
    dev.name = name
    dev.phys = phys
    if keys is None:
        keys = [e.KEY_ESC, e.KEY_SPACE]
    dev.capabilities.return_value = {e.EV_KEY: keys}
    return dev


def test_get_available_devices_skips_device_failing_on_open():
    valid_kb = _make_device(name="Main Keyboard")

    def fake_input_device(path):
        if path == "/dev/input/event15":
            raise BrokenPipeError(32, "Broken pipe", path)
        if path == "/dev/input/event16":
            raise PermissionError(13, "Permission denied", path)
        return valid_kb

    with (
        mock.patch.object(
            ku,
            "list_devices",
            return_value=[
                "/dev/input/event15",
                "/dev/input/event16",
                "/dev/input/event3",
            ],
        ),
        mock.patch.object(ku, "InputDevice", side_effect=fake_input_device),
        mock.patch.object(ku.log, "warning") as mock_warn,
    ):
        devices = ku.get_available_devices()

    assert devices == [valid_kb]
    assert mock_warn.call_count == 2
    valid_kb.close.assert_not_called()


def test_get_available_devices_skips_device_failing_on_inspect():
    broken_dev = _make_device(name="Flaky Device")
    broken_dev.capabilities.side_effect = OSError("Device disconnected")
    valid_kb = _make_device(name="Main Keyboard")

    devices_by_path = {
        "/dev/input/event10": broken_dev,
        "/dev/input/event3": valid_kb,
    }

    with (
        mock.patch.object(ku, "list_devices", return_value=list(devices_by_path)),
        mock.patch.object(ku, "InputDevice", side_effect=devices_by_path.__getitem__),
        mock.patch.object(ku.log, "warning") as mock_warn,
    ):
        devices = ku.get_available_devices()

    assert devices == [valid_kb]
    broken_dev.close.assert_called_once()
    valid_kb.close.assert_not_called()
    assert mock_warn.call_count == 1


def test_get_available_devices_closes_non_keyboard_devices():
    mouse = _make_device(name="USB Mouse", keys=[])
    uinput = _make_device(name="py-evdev-uinput", phys="py-evdev-uinput")
    valid_kb = _make_device(name="Main Keyboard")

    devices_by_path = {
        "/dev/input/event1": mouse,
        "/dev/input/event2": uinput,
        "/dev/input/event3": valid_kb,
    }

    with (
        mock.patch.object(ku, "list_devices", return_value=list(devices_by_path)),
        mock.patch.object(ku, "InputDevice", side_effect=devices_by_path.__getitem__),
    ):
        devices = ku.get_available_devices()

    assert devices == [valid_kb]
    mouse.close.assert_called_once()
    uinput.close.assert_called_once()
    valid_kb.close.assert_not_called()
