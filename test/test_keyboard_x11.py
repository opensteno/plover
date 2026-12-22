from types import SimpleNamespace
from unittest import mock

import pytest

x11 = pytest.importorskip("plover.oslayer.linux.keyboardcontrol_x11")


def test_modifier_keycodes_are_not_reused():
    display = mock.Mock()
    display.display.info = SimpleNamespace(
        min_keycode=8,
        max_keycode=12,
    )
    display.get_keyboard_mapping.return_value = [
        [x11.XK.string_to_keysym("BackSpace")],
        [x11.XK.string_to_keysym("Alt_L")],
        [0],
        [0],
        [0x0100751F, 0, x11.KeyboardEmulation.PLOVER_MAPPING_KEYSYM],
    ]
    display.get_modifier_mapping.return_value = [
        [],
        [],
        [],
        [9, 10, 12],
        [],
        [],
        [],
        [],
    ]

    with mock.patch.object(x11, "Display", return_value=display):
        keyboard = x11.KeyboardEmulation()

    reusable = {mapping.keycode for mapping in keyboard._custom_mappings_queue}

    assert reusable == {11}
    assert 0x0100751F not in keyboard._keymap
    assert x11.XK.string_to_keysym("Alt_L") in keyboard._keymap
