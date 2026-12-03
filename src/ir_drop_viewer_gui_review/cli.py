"""Command-line entry point for the IR-drop viewer."""

from __future__ import annotations

import sys

from ir_drop_viewer_gui_review.core.reader import load_bundle, RunBundleError
from ir_drop_viewer_gui_review.core.model import Run
from ir_drop_viewer_gui_review.gui.app import MainWindow


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    run_dir = None
    for i, arg in enumerate(argv):
        if arg in ("--run",) and i + 1 < len(argv):
            run_dir = argv[i + 1]
        elif not arg.startswith("-") and run_dir is None:
            run_dir = arg

    app = None
    try:
        from PyQt6 import QtWidgets
        app = QtWidgets.QApplication(argv)
    except Exception as exc:  # pragma: no cover - Qt not available
        print(f"failed to start Qt: {exc}", file=sys.stderr)
        return 2

    if run_dir is None:
        print("usage: ir-drop-viewer-gui-review [--run] <run-bundle-dir>", file=sys.stderr)
        return 2

    try:
        bundle = load_bundle(run_dir)
    except RunBundleError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    run = Run.from_bundle(bundle)
    window = MainWindow(run)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
