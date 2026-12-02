"""Group leakage audit for molecular and scientific benchmarks."""
def audit(train_groups,test_groups):
    a,b=set(train_groups),set(test_groups)
    if not a or not b: raise ValueError("Both partitions must be nonempty")
    overlap=a&b
    return {"train_groups":len(a),"test_groups":len(b),"overlap_count":len(overlap),"valid":not overlap}
def require_disjoint(train_groups,test_groups):
    result=audit(train_groups,test_groups)
    if not result["valid"]: raise ValueError("Group leakage detected")
    return result
