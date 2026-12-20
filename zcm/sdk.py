"""Thin Python SDK around the local SCM service facade."""
from .chemistry_api import ChemistryAPI
from scm.perception import capabilities, perceive

class ZCMClient:
    def __init__(self): self.chemistry=ChemistryAPI()

    def perception(self, operation, payload, *, mode):
        """Run a device-independent perception operation."""
        return perceive(operation, payload, mode=mode)

    def perception_capabilities(self):
        return capabilities()
