import hashlib,io,urllib.request,json
import numpy as np,pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors,Crippen,rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
url="https://raw.githubusercontent.com/deepchem/deepchem/108af2176a5f876c2df1df922baadb02d647c826/datasets/delaney-processed.csv"
raw=urllib.request.urlopen(url,timeout=30).read()
assert hashlib.sha256(raw).hexdigest()=="8c06a76f0c6487d29ab0f903e6a7a7139f189ab3c1178f159c8be8964602f189"
df=pd.read_csv(io.BytesIO(raw)); X=[];y=[];groups=[]
for _,r in df.iterrows():
 m=Chem.MolFromSmiles(r.smiles)
 if m is None: continue
 X.append([Descriptors.MolWt(m),Crippen.MolLogP(m),rdMolDescriptors.CalcTPSA(m),rdMolDescriptors.CalcNumHBD(m),rdMolDescriptors.CalcNumRotatableBonds(m)])
 y.append(r["measured log solubility in mols per litre"]);groups.append(MurckoScaffold.MurckoScaffoldSmiles(mol=m))
X=np.array(X);y=np.array(y);groups=np.array(groups)
tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(X,y,groups))
assert not set(groups[tr])&set(groups[te])
s=StandardScaler().fit(X[tr]);a=s.transform(X[tr]);b=s.transform(X[te])
models={"ridge":Ridge(alpha=10),"mlp":MLPRegressor(hidden_layer_sizes=(32,16),max_iter=500,random_state=42)}
metrics={}
for name,m in models.items():
 m.fit(a,y[tr]);metrics[name]=float(mean_absolute_error(y[te],m.predict(b)))
print(json.dumps({"metrics":metrics,"train":len(tr),"test":len(te),"dataset_sha256":hashlib.sha256(raw).hexdigest(),"license":"dataset-specific redistribution rights unconfirmed; research only"}))
