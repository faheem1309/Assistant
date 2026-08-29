from enum import Enum

class Risk(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    ORANGE = "orange"
    RED = "red"

class PermissionManager:
    def allowed(self, risk: Risk, confirmed=False):
        if risk in (Risk.GREEN, Risk.YELLOW):
            return True
        if risk == Risk.ORANGE:
            return confirmed
        return False
