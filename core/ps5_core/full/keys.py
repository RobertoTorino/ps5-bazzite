# SPDX-License-Identifier: GPL-3.0-or-later
"""Core's controller support with two buttons more, the menu button and Y, for the window's pad_button(). The
controller is not read at all while another window, such as the game, has the focus."""

from __future__ import annotations

from PyQt6.QtCore import Qt

from ..exit_keys import ExitKeys, PadReader


class Reader(PadReader):
    def __init__(self) -> None:
        super().__init__()
        for name in ("y", "start"):
            self.buttons[getattr(self.pygame, f"CONTROLLER_BUTTON_{name.upper()}")] = name


class Keys(ExitKeys):
    def __init__(self, app, source_factory=Reader, **options) -> None:
        super().__init__(app, source_factory=source_factory, **options)

    def start(self) -> bool:
        started = super().start()
        if self.app.applicationState() != Qt.ApplicationState.ApplicationActive:
            self.timer.stop()
        return started

    def _state_changed(self, state) -> None:
        super()._state_changed(state)
        if state != Qt.ApplicationState.ApplicationActive:
            self._let_go()
            self.timer.stop()
        elif self.source is not None:
            self.timer.start()

    def handle(self, kind: str, name: str, value, acting: bool = True) -> None:
        if kind == "button" and name in ("y", "start"):
            window = self.app.activeWindow()
            if value and acting and self.app.activePopupWidget() is None and hasattr(window, "pad_button"):
                window.pad_button(name)
            return
        super().handle(kind, name, value, acting)
