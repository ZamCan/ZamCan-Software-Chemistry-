"""Normalize UniProt annotations without promoting predictions to experiments."""
def annotations(record,release):
    if not isinstance(release,str) or not release.strip(): raise ValueError("Release required")
    accession=record["primaryAccession"]
    if not accession or not isinstance(accession,str): raise ValueError("Accession required")
    out=[]
    for comment in record.get("comments",[]):
        for item in comment.get("texts",[]):
            value=item.get("value")
            if not isinstance(value,str) or not value.strip(): continue
            evidence=[dict(e) for e in item.get("evidences",[])]
            out.append(dict(topic=comment.get("commentType","UNKNOWN"),value=value,source="https://www.uniprot.org/uniprotkb/"+accession+"/entry",version=release,license="CC BY 4.0",evidence=evidence,status="pending_review"))
    return out
