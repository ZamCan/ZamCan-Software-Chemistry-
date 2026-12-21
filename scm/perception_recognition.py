"""Small trainable image appearance baseline with abstention and held-out groups.

No network, pre-trained weights or claimed semantic truth. Real labels and
rights records must come from the dataset owner. The model is not a chemical
or biological identification instrument.
"""
from __future__ import annotations

import hashlib
from .perception import _decode_image, _numpy, number, OBJECT_KNOWLEDGE

VERSION="zcm-appearance-prototype-v1"
DIM=48+24+2
MAX_RECORDS=128
MAX_LABELS=16


def _features(blob):
    np=_numpy()
    from PIL import Image
    raw=_decode_image(blob)
    identity=hashlib.sha256(str(raw.shape).encode()+raw.tobytes()).hexdigest()
    # Fixed-size deterministic descriptor: coarse spatial RGB, channel
    # histograms, horizontal/vertical luminance gradient magnitudes.
    pixels=np.asarray(Image.fromarray(raw).resize((32,32),Image.Resampling.BILINEAR),dtype=float)/255
    grid=pixels.reshape(4,8,4,8,3).mean(axis=(1,3)).flatten()
    hist=np.concatenate([np.histogram(pixels[:,:,i],bins=8,range=(0,1))[0]/1024 for i in range(3)])
    lum=pixels@np.array([.2126,.7152,.0722])
    edges=[float(np.abs(np.diff(lum,axis=i)).mean()) for i in (0,1)]
    descriptor=np.concatenate([grid,hist,edges])
    return descriptor,identity


def _text(v,label,maxlen=128):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:
        raise ValueError(f"Invalid {label}")
    return v.strip()


def _thresholds(max_distance,min_margin):
    d=number(max_distance,"maximum distance",positive=True)
    m=number(min_margin,"minimum margin",positive=True)
    if not 0.001<=d<=1 or not 0.001<=m<=1:
        raise ValueError("Descriptor thresholds outside [0.001, 1]")
    return d,m


def _classify(feature,centroids,d,m,np):
    distances=sorted((float(np.sqrt(np.mean((feature-center)**2))),label)
                     for label,center in centroids.items())
    nearest,label=distances[0]; margin=distances[1][0]-nearest
    return (label if nearest<=d and margin>=m else None),nearest,margin


def _records(rows,np,*,training):
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_RECORDS:
        raise ValueError("Provide bounded nonempty record list")
    result=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"label","specimen_id","image_base64","rights_reference","data_kind"}:
            raise ValueError("Each image record needs label, specimen_id, bytes, rights_reference and data_kind")
        label=row["label"]
        if label is None:
            if training: raise ValueError("Unknown/negative examples belong in held-out validation")
        else:
            label=_text(label,"label").casefold()
        specimen=_text(row["specimen_id"],"physical specimen/session group")
        _text(row["rights_reference"],"rights or consent reference",256)
        kind=row["data_kind"]
        if kind not in ("real","synthetic"):
            raise ValueError("Declare real or synthetic data")
        feature,identity=_features(row["image_base64"])
        result.append((label,specimen,feature,identity,kind))
    return result


def train_appearance_model(training,validation,*,max_distance=.12,min_margin=.04):
    """Fit class centroids on supplied images, then evaluate held-out groups.

    Defaults are conservative engineering hyperparameters rather than
    scientifically calibrated probabilities. A passing small validation set
    is not external validation. No real dataset is bundled.
    """
    if not isinstance(training,list) or not isinstance(validation,list) or len(training)+len(validation)>MAX_RECORDS:
        raise ValueError("At most 128 total images per run")
    total=sum(len(r.get("image_base64","")) for r in training+validation
              if isinstance(r,dict) and isinstance(r.get("image_base64"),str))
    if total>32_000_000:
        raise ValueError("Training input byte budget exceeded")
    np=_numpy()
    d,m=_thresholds(max_distance,min_margin)
    tr=_records(training,np,training=True); va=_records(validation,np,training=False)
    if {r[1] for r in tr}&{r[1] for r in va}:
        raise ValueError("Physical specimen/session groups must not overlap between splits")
    groups={}
    for label,specimen,*_ in tr+va:
        if specimen in groups and groups[specimen]!=label:
            raise ValueError("Conflicting labels for the same specimen group")
        groups[specimen]=label
    identities=[r[3] for r in tr+va]
    if len(set(identities))!=len(identities):
        raise ValueError("Duplicate decoded images in training or validation")
    labels=sorted({r[0] for r in tr})
    if not 2<=len(labels)<=MAX_LABELS:
        raise ValueError("Train at least 2 and at most 16 classes")
    for label in labels:
        if len({r[1] for r in tr if r[0]==label})<2:
            raise ValueError("Each class needs two independent training groups")
        if not any(r[0]==label for r in va):
            raise ValueError("Each class needs held-out labeled validation")
    if not any(r[0] is None for r in va) or any(r[0] is not None and r[0] not in labels for r in va):
        raise ValueError("Validation needs unknown negatives and only trained known labels")
    centers={label:np.mean([r[2] for r in tr if r[0]==label],axis=0) for label in labels}
    known=unknown=correct=wrong=refused=accepted_unknown=0
    details=[]
    for label,group,feat,_,kind in va:
        predicted,nearest,margin=_classify(feat,centers,d,m,np)
        if label is None:
            unknown+=1; accepted_unknown+=int(predicted is not None)
        else:
            known+=1
            correct+=int(predicted==label)
            wrong+=int(predicted is not None and predicted!=label)
            refused+=int(predicted is None)
        details.append({"specimen_id":group,"expected":label,"candidate":predicted,
                        "distance":nearest,"margin":margin,"data_kind":kind})
    kind="declared_real" if all(r[4]=="real" for r in tr+va) else "synthetic_or_mixed"
    report={"known_count":known,"unknown_count":unknown,"correct_known":correct,
            "wrong_known":wrong,"abstained_known":refused,"accepted_unknown":accepted_unknown,
            "all_validation_checks_passed":correct==known and accepted_unknown==0,
            "data_kind":kind,"observations":details,
            "limitation":"Declared specimen groups and rights are not independently verified. Near-duplicate images may escape exact duplicate checks; this is not certification."}
    model={"version":VERSION,"data_kind":kind,"max_distance":d,"min_margin":m,
           "centroids":{k:v.tolist() for k,v in centers.items()},
           "validation_summary":{k:report[k] for k in ("known_count","unknown_count","correct_known","wrong_known","abstained_known","accepted_unknown","all_validation_checks_passed")}}
    return {"model":model,"evaluation":report}


def recognize_image(image_base64,model):
    """Candidate appearance label or abstention from a supplied prototype model."""
    np=_numpy()
    if not isinstance(model,dict) or set(model)!={"version","data_kind","max_distance","min_margin","centroids","validation_summary"} or model["version"]!=VERSION:
        raise ValueError("Unsupported appearance model format")
    if model["data_kind"] not in ("declared_real","synthetic_or_mixed"):
        raise ValueError("Invalid model provenance")
    d,m=_thresholds(model["max_distance"],model["min_margin"])
    raw=model["centroids"]
    if not isinstance(raw,dict) or not 2<=len(raw)<=MAX_LABELS:
        raise ValueError("Invalid centroid count")
    centers={}
    for label,vector in raw.items():
        label2=_text(label,"class label").casefold()
        if label2 in centers or not isinstance(vector,list) or len(vector)!=DIM:
            raise ValueError("Invalid centroid label or dimension")
        center=np.asarray([number(v,"descriptor component") for v in vector])
        if np.min(center)<0 or np.max(center)>1:
            raise ValueError("Descriptor component out of range")
        centers[label2]=center
    # Caller-supplied validation metadata is not proof or authenticated data.
    summary=model["validation_summary"]
    if not isinstance(summary,dict) or summary.get("all_validation_checks_passed") is not True:
        return {"status":"abstained","reason":"Model lacks a passing declared held-out evaluation"}
    feature,_=_features(image_base64)
    label,nearest,margin=_classify(feature,centers,d,m,np)
    out={"status":"experimental_candidate" if label is not None else "abstained",
         "candidate":label,"distance":nearest,"margin":margin,"model_data_kind":model["data_kind"],
         "limitation":"Appearance-only candidate. Scores are not confidence probabilities; model metadata is untrusted. No chemical, biological, hidden material or provenance identification."}
    if label is not None and model["data_kind"]=="synthetic_or_mixed":
        out["status"]="synthetic_demo_candidate"
    if label is not None:
        out["knowledge"]=OBJECT_KNOWLEDGE.get(label)
    return out
