"""Stage biological records in reviewed scientific memory; never auto-approve."""
from zcm.protein_ingest import annotations
def stage_protein(memory,record,release):
    accession=record["primaryAccession"]
    rows=annotations(record,release)
    return [memory.propose("protein:"+accession+":"+r["topic"]+":"+str(i),{"annotation":r["value"],"evidence":r["evidence"],"license":r["license"]},r["source"],r["version"]) for i,r in enumerate(rows)]
