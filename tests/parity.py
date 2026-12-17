import json, subprocess, pathlib, sys, numpy as np, pandas as pd
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from train import encode
m=json.loads((root/'demo/metrics.json').read_text())
rng=np.random.default_rng(45)
cases=[dict(type=int(rng.integers(1,3)),age=int(rng.integers(0,121)),photos=int(rng.integers(0,21)),ster=int(rng.integers(1,4)),vacc=int(rng.integers(1,4))) for _ in range(100)]
d=pd.DataFrame(cases).rename(columns={'type':'Type','age':'Age','photos':'PhotoAmt','ster':'Sterilized','vacc':'Vaccinated'})
p=1/(1+np.exp(-(encode(d,m['selected']=='M1')@np.array(m['coef'])+m['intercept'])))
code="const C=require('./demo/core.js'); const m=require('./demo/metrics.json'); const a=JSON.parse(process.argv[1]); console.log(JSON.stringify(a.map(c=>C.predict(c,m))))"
q=np.array(json.loads(subprocess.check_output(['node','-e',code,json.dumps(cases)],cwd=root)))
error=float(np.max(np.abs(p-q)))
assert error<1e-12
print(f'PASS Python/JavaScript parity, n=100, maximum absolute error={error:.3e}')
