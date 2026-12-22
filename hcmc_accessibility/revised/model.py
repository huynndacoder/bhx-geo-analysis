"""Fixed 1km network coverage maximization, explicitly restricted to selected jurisdiction."""
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent/'outputs'
def load_model():
    with np.load(O/'coverage_model.npz') as z:return {k:z[k] for k in z.files}
def solve(model,ward_index=None,k=3):
    """None = all TP.HCM; else candidates AND target demand restricted to ward.
    Existing city stores remain unchanged. The sparse matrix contains only
    baseline-resolved demand above 1km now within 1km of a candidate.
    Unknown routes never counted as newly served.
    """
    assert 1<=k<=20
    p=model['population']; cw=model['candidate_ward']; dw=model['demand_ward']
    ci=model['candidate']; di=model['demand']; base=model['baseline_distance']
    target=np.ones(len(p),bool) if ward_index is None else dw==ward_index
    allowed=np.ones(len(cw),bool) if ward_index is None else cw==ward_index
    eligible=int(allowed.sum())
    keep=allowed[ci]&target[di];ci=ci[keep];di=di[keep]
    covered=np.zeros(len(p),bool);choices=[];gain=0.
    for step in range(1,min(k,eligible)+1):
        live=~covered[di]; scores=np.bincount(ci[live],weights=p[di[live]],minlength=len(cw)).astype(float,copy=False)
        scores[~allowed]=-np.inf
        winner=int(np.argmax(scores));marginal=float(scores[winner])
        if marginal<=1e-8:break
        newly=di[(ci==winner)&~covered[di]]
        assert len(np.unique(newly))==len(newly)
        exact=float(p[newly].sum());assert np.isclose(exact,marginal,rtol=1e-10)
        covered[newly]=True;gain+=exact;allowed[winner]=False
        choices.append(dict(step=step,candidate_id=winner,marginal_population=exact,cumulative_population=gain))
    assert (not covered.any()) or np.all(target[covered] & (base[covered]>1000))
    assert np.isclose(gain,p[covered].sum())
    baseline=float(p[target&(base<=1000)].sum());total=float(p[target].sum())
    return dict(ward_index=ward_index,requested=k,selected=len(choices),eligible=eligible,baseline_covered=baseline,routed_population=total,newly_covered=gain,after_covered=baseline+gain,
        before_pct=100*baseline/total if total else None,after_pct=100*(baseline+gain)/total if total else None,
        cells_newly_covered=model['demand_cell_id'][covered],choices=pd.DataFrame(choices,columns=['step','candidate_id','marginal_population','cumulative_population']))
