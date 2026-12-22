"""Weighted maximum coverage for demand attached to the walking graph."""
from pathlib import Path
import numpy as np
import pandas as pd

O = Path(__file__).resolve().parent / 'outputs'
CHOICE_COLUMNS = ['step','candidate_id','marginal_population','cumulative_population','new_outside','new_no_path']

def load_model():
    with np.load(O/'coverage_model.npz') as z:
        return {k:z[k] for k in z.files}

def scope_matrix(model, ward_index=None):
    p=model['population']; cw=model['candidate_ward']; dw=model['demand_ward']
    target=np.ones(len(p),bool) if ward_index is None else dw==ward_index
    allowed=np.ones(len(cw),bool) if ward_index is None else cw==ward_index
    ci=model['candidate']; di=model['demand']
    keep=allowed[ci]&target[di]
    return target,allowed,ci[keep],di[keep]

def solve(model,ward_index=None,k=3):
    """Existing city stores remain sources. no_path can gain service;
    no_snap is excluded. Both new sites and beneficiaries lie inside the scope."""
    assert 1<=k<=20
    p=model['population']; base=model['baseline_distance']; no_path=model['demand_no_path']
    target,allowed,ci,di=scope_matrix(model,ward_index)
    eligible=int(allowed.sum()); covered=np.zeros(len(p),bool); choices=[]; gain=0.
    for step in range(1,min(k,eligible)+1):
        live=~covered[di]
        scores=np.bincount(ci[live],weights=p[di[live]],minlength=len(allowed)).astype(float,copy=False)
        scores[~allowed]=-np.inf
        winner=int(np.argmax(scores)); marginal=float(scores[winner])
        if marginal<=1e-8:break
        newly=di[(ci==winner)&~covered[di]]
        assert len(np.unique(newly))==len(newly)
        exact=float(p[newly].sum()); assert np.isclose(exact,marginal,rtol=1e-10)
        covered[newly]=True;gain+=exact;allowed[winner]=False
        choices.append(dict(step=step,candidate_id=winner,marginal_population=exact,cumulative_population=gain,
                            new_outside=float(p[newly[~no_path[newly]]].sum()),new_no_path=float(p[newly[no_path[newly]]].sum())))
    assert not covered.any() or np.all(target[covered] & (base[covered]>1000))
    assert np.isclose(gain,p[covered].sum())
    baseline=float(p[target&(base<=1000)].sum());total=float(p[target].sum())
    routed=float(p[target&~no_path].sum()); npop=float(p[target&no_path].sum())
    return dict(ward_index=ward_index,requested=k,selected=len(choices),eligible=eligible,
        baseline_covered=baseline,routed_population=routed,eligible_population=total,no_path_population=npop,
        newly_covered=gain,new_outside=float(p[covered&~no_path].sum()),new_no_path=float(p[covered&no_path].sum()),
        after_covered=baseline+gain,before_pct=100*baseline/total if total else None,
        after_pct=100*(baseline+gain)/total if total else None,
        cells_newly_covered=model['demand_cell_id'][covered],choices=pd.DataFrame(choices,columns=CHOICE_COLUMNS))
