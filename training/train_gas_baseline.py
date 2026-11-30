import numpy as np, json, pathlib
from sklearn.neural_network import MLPRegressor
rng=np.random.default_rng(42)
X=rng.uniform(-1,1,(6000,3))
# log pressure = log amount + log temperature - log volume + log R
y=X[:,0]+X[:,1]-X[:,2]
m=MLPRegressor(hidden_layer_sizes=(16,),random_state=42,max_iter=500,tol=1e-7)
m.fit(X[:4800],y[:4800])
e=np.abs(np.expm1(m.predict(X[4800:])-y[4800:]))
out={"schema":1,"domain":"synthetic ideal gas log relation","seed":42,"train":4800,"test":1200,"median_relative_error":float(np.median(e)),"max_relative_error":float(e.max()),"weights":[a.tolist() for a in m.coefs_],"biases":[a.tolist() for a in m.intercepts_],"activation":"relu","iterations":m.n_iter_}
pathlib.Path("zcm_gas_baseline.json").write_text(json.dumps(out))
print({k:v for k,v in out.items() if k not in ("weights","biases")})