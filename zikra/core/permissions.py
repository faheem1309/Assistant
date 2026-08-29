from enum import Enum

class Risk(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    ORANGE = "orange"
    RED = "red"

class PermissionManager:
    """Central policy used by every registered action."""
    def __init__(self, settings=None):
        self.settings = settings or {}

    def allowed(self, risk: Risk, confirmed=False):
        if risk is Risk.RED:
            return False
        if risk is Risk.ORANGE:
            return confirmed
        return True

    def explanation(self, risk: Risk):
        if risk is Risk.ORANGE:
            return "This action can change files or download data and needs your approval."
        if risk is Risk.RED:
            return "This action is blocked by Zikra's safety policy."
        return "This action is permitted and will be logged."
