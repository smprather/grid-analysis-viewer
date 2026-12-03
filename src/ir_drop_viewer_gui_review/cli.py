"""Command-line entry point for the IR-drop viewer."""

from __future__ import annotations

import sys
import threading

from ir_drop_viewer_gui_review.core.reader import load_bundle, RunBundleError
from ir_drop_viewer_gui_review.core.model import Run
from ir_drop_viewer_gui_review.gui.app import MainWindow


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    run_dir = None
    remote = False
    remote_port = 8765
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--run",) and i + 1 < len(argv):
            run_dir = argv[i + 1]
            i += 2
        elif arg == "--remote":
            remote = True
            i += 1
        elif arg == "--remote-port" and i + 1 < len(argv):
            remote_port = int(argv[i + 1])
            i += 2
        elif not arg.startswith("-") and run_dir is None:
            run_dir = arg
            i += 1
        else:
            print(f"unknown argument: {arg}", file=sys.stderr)
            return 2

    app = None
    try:
        from PyQt6 import QtWidgets
        app = QtWidgets.QApplication(argv)
    except Exception as exc:  # pragma: no cover - Qt not available; BLE001 intentional
        print(f"failed to start Qt: {exc}", file=sys.stderr)
        return 2

    if run_dir is None:
        print("usage: ir-drop-viewer-gui-review [--run] <run-bundle-dir> [--remote [--remote-port N]]",
              file=sys.stderr)
        return 2

    try:
        bundle = load_bundle(run_dir)
    except RunBundleError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    run = Run.from_bundle(bundle)
    window = MainWindow(run)
    window.show()

    if remote:
        from ir_drop_viewer_gui_review.remote.server import serve
        from ir_drop_viewer_gui_review.remote.api import RemoteControl

        api = RemoteControl(window)
        thread = threading.Thread(
            target=serve, args=(api,), kwargs={"port": remote_port},
            daemon=True,
        )
        thread.start()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
