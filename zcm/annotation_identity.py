"""Order-independent annotation identity; changes require explicit review."""
import hashlib
import json
import unicodedata
def annotation_key(accession, topic, value):
    fields=[unicodedata.normalize("NFC",x).strip() for x in (accession,topic,value)]
    if not all(fields): raise ValueError("Empty identity field")
    digest=hashlib.sha256(json.dumps(fields,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()
    return "protein:"+fields[0]+":"+digest
