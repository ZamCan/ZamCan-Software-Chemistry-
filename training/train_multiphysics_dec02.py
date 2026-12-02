import time,json,pathlib,numpy as np
from sklearn.neural_network import MLPRegressor
rng=np.random.default_rng(20261202)
# Dimensionless synthetic references: equilibrium fraction, kinetic decay,
# saturation, thermal expansion ratio. Not experimental measurements.
def target(x):
 a,b,c,d=x.T
 return np.column_stack([a/(a+b),np.exp(-a*b),c/(c+d),1+a*b*.01])
X=rng.uniform(.1,2,(40000,4)); V=rng.uniform(.1,2,(6000,4)); T=rng.uniform(.1,2,(6000,4))
O=rng.uniform(2.1,3,(3000,4)); Y=target(X)
m=MLPRegressor(hidden_layer_sizes=(64,64,32),random_state=42,max_iter=1)
start=time.monotonic(); best=float("inf"); epoch=0
path=pathlib.Path("zcm_multiphysics_dec02.json")
while time.monotonic()-start<930:
 for idx in np.array_split(rng.permutation(len(X)),40): m.partial_fit(X[idx],Y[idx])
 epoch+=1
 score=float(np.mean(np.abs(m.predict(V)-target(V))))
 if score<best:
  best=score
  artifact=dict(schema=1,domain="synthetic dimensionless reference functions",activation="relu",seed=20261202,epoch=epoch,validation_mae=best,weights=[w.tolist() for w in m.coefs_],biases=[b.tolist() for b in m.intercepts_],input_bounds=[.1,2],train=40000,validation=6000,test=6000)
  tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(artifact,indent=2));tmp.replace(path)
a=json.loads(path.read_text());m.coefs_=[np.array(w) for w in a["weights"]];m.intercepts_=[np.array(b) for b in a["biases"]]
a.update(test_mae=np.mean(np.abs(m.predict(T)-target(T)),axis=0).tolist(),ood_mae=np.mean(np.abs(m.predict(O)-target(O)),axis=0).tolist(),elapsed_seconds=time.monotonic()-start,total_epochs=epoch)
path.write_text(json.dumps(a,indent=2));print({k:v for k,v in a.items() if k not in ("weights","biases")})
