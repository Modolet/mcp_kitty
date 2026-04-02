class KittyControlError(Exception):
    code = "kitty_control_error"


class SessionNotFoundError(KittyControlError):
    code = "session_not_found"


class WindowNotFoundError(KittyControlError):
    code = "window_not_found"


class WindowMatchAmbiguousError(KittyControlError):
    code = "window_match_ambiguous"
