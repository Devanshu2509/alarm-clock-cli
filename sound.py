"""Cross-platform audible alerts."""

try:
    import winsound
except ImportError:
    winsound = None


def play_alert() -> None:
    if winsound is not None:
        try:
            winsound.MessageBeep()
            return
        except RuntimeError:
            pass
    print("\a", end="", flush=True)
