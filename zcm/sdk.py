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

    def analyze_observation(self, request, *, mode):
        """Analyze a host-authorized observation through the portable boundary."""
        from .perception_bridge import analyze_observation
        return analyze_observation(request, mode=mode)

    def train_appearance_model(self, training, validation, **thresholds):
        """Fit experimental prototypes from caller-authorized labeled images."""
        from scm.perception_recognition import train_appearance_model
        return train_appearance_model(training, validation, **thresholds)
