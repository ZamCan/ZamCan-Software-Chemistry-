"""Stage biological records in reviewed scientific memory; never auto-approve."""
from zcm.protein_ingest import annotations
from zcm.annotation_identity import annotation_key
def stage_protein(memory,record,release):
    accession=record["primaryAccession"]
    rows=annotations(record,release)
    return [memory.propose(annotation_key(accession,r["topic"],r["value"]),{"annotation":r["value"],"evidence":r["evidence"],"license":r["license"]},r["source"],r["version"]) for r in rows]
