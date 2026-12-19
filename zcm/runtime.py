"""Versioned, UI-independent scientific runtime."""
from zcm.unit_dispatch import dispatch
from zcm.scientific_memory import ScientificMemory
class Runtime:
    api_version="1.0"
    def __init__(self,memory_path):
        self.memory=ScientificMemory(memory_path)
    def compute(self,intent,parameters,confirmed=False):
        return {"api_version":self.api_version,**dispatch(intent,parameters,confirmed)}
    def recall(self,topic):
        return {"api_version":self.api_version,"facts":self.memory.recall(topic)}
    def close(self):
        self.memory.db.close()

    def qualitative_sheet(self, observations, *, extended=False, query=None):
        from zcm.lab_sheet import assess_sheet
        return {"api_version": self.api_version,
                **assess_sheet(observations, extended=extended, query=query)}
