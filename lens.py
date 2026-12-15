"""Reproducible synthetic overtime opportunity audit. Python 3.10+ and NumPy."""
import argparse
import json
from pathlib import Path
from html import escape
import numpy as np

SEED = 28416
WEEKS, WORKERS, OFFERS = 104, 6000, 10
GROUPS = ('Fixed schedule', 'Flexible schedule')
SHIFTS = ('Day', 'Evening', 'Overnight')

def generate(start, end, team):
    """Rows are worker × week × offer; columns are [eligible hours, awarded hours]."""
    rng = np.random.default_rng(SEED)
    ids = np.arange(WORKERS)[:, None]
    base_group = ids % 2
    worker_team = ids // 2 % 5
    total = np.zeros((2, 3, 2), dtype=np.int64)
    full = [0, 0, 0]
    for week in range(1, WEEKS + 1):
        shape = (WORKERS, OFFERS)
        shift = rng.integers(0, 3, size=shape)
        # Flexible schedules have broader overnight availability; assignment is
        # intentionally also biased within shifts after week 52.
        probs = np.array([[.86, .62, .34], [.58, .74, .93]])
        available = rng.random(shape) < probs[base_group, shift]
        qualified = rng.random(shape) < (.88 + .025 * (worker_team % 3))
        eligible = available & qualified
        hours = rng.integers(1, 5, size=shape)
        base = np.array([.55, .37, .23])[shift]
        seasonal = .035 * np.cos(2 * np.pi * week / 26)
        bias = np.where(base_group == 1, .10 if week > 52 else .025, 0.)
        awarded = eligible & (rng.random(shape) < base + seasonal + bias)
        assert not np.any(awarded & ~eligible)
        full[0] += awarded.size
        full[1] += int((eligible * hours).sum())
        full[2] += int((awarded * hours).sum())
        if start <= week <= end:
            team_ok = (worker_team == team) if team is not None else True
            bucket = (base_group * 3 + shift)[np.broadcast_to(team_ok, shape)]
            def sum_hours(mask):
                h = (mask * hours)[np.broadcast_to(team_ok, shape)]
                return np.bincount(bucket, weights=h, minlength=6).astype(np.int64).reshape(2,3)
            total[:,:,0] += sum_hours(eligible)
            total[:,:,1] += sum_hours(awarded)
    assert full[0] == WEEKS * WORKERS * OFFERS >= 6_000_000
    assert 0 < full[2] < full[1]
    return total, full

def summarize(matrix, policy):
    e, a = matrix[:,:,0], matrix[:,:,1]
    if not np.all(e > 0):
        raise ValueError('Every shift/group must have eligible hours for standardization')
    raw = a.sum(axis=1) / e.sum(axis=1)
    w = e.sum(axis=0)/e.sum()
    r = a/e
    std = r @ w
    # Reallocate within each shift in proportion to eligible hours. Fractional
    # hours represent a planning expectation, not individual awards.
    p = a.sum(axis=0)/e.sum(axis=0)
    ideal = e * p
    modeled = a*(1-policy)+ideal*policy
    assert np.allclose(modeled.sum(axis=0),a.sum(axis=0)) and np.all(modeled <= e)
    cr = modeled/e
    return dict(raw=raw.tolist(), standardized=std.tolist(), shift_rates=r.tolist(),
                scenario_rates=cr.tolist(), scenario= (cr @ w).tolist(),
                weights=w.tolist(), eligible=e.tolist(), actual_awarded=a.tolist(),
                reallocated_hours=round(float(np.abs(a-modeled).sum()/2),2))

def chart(dst, s, start, end, policy):
    scale=lambda x: 220+480*x
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="380" viewBox="0 0 760 380" role="img" aria-labelledby="t d">',
           '<title id="t">Overtime opportunity by shift and schedule</title>',
           '<desc id="d">Observed awarded hours per eligible hour with fixed and flexible schedules shown separately. Dot position and labels both indicate rates.</desc>',
           '<rect width="760" height="380" rx="12" fill="#eef1f4"/>',
           '<g font-family="system-ui,sans-serif" fill="#222945">',
           '<text x="32" y="36" font-size="23" font-weight="700">Where opportunity differs</text>',
           f'<text x="32" y="63" font-size="14">Weeks {start}–{end} • observed award hours / eligible hours</text>']
    for i in range(5):
        pct=i*20; x=scale(pct/100)
        parts += [f'<path d="M{x} 92V270" stroke="#bdc5d2"/>', f'<text x="{x}" y="86" font-size="12" text-anchor="middle">{pct}%</text>']
    for i,n in enumerate(SHIFTS):
        y=124+i*58
        a,b=(s['shift_rates'][k][i] for k in range(2))
        parts += [f'<text x="32" y="{y+5}" font-size="15">{escape(n)}</text>',
                  f'<path d="M{scale(a)} {y}H{scale(b)}" stroke="#747b9a" stroke-width="3"/>',
                  f'<circle cx="{scale(a)}" cy="{y}" r="7" fill="#3e4087"/>',
                  f'<path d="M{scale(b)-7} {y-7}h14v14h-14Z" fill="#ae590c"/>',
                  f'<text x="{scale(a)}" y="{y+25}" font-size="12" text-anchor="end">{a:.1%}</text>',
                  f'<text x="{scale(b)}" y="{y-12}" font-size="12">{b:.1%}</text>']
    parts += ['<text x="32" y="301" font-size="14">● Fixed schedule      ■ Flexible schedule</text>',
              f'<text x="32" y="331" font-size="14">Standardized gap: {gap(s["standardized"]):+.2f} pp; {policy:.0%} equalization: {gap(s["scenario"]):+.2f} pp</text>',
              '<text x="32" y="353" font-size="12">Synthetic data only • scenario conserves awarded hours within each shift</text></g></svg>']
    Path(dst).write_text('\n'.join(parts), encoding='utf-8')

def gap(pair):
    return 100*(pair[1]-pair[0])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--start',type=int,default=53)
    p.add_argument('--end',type=int,default=104)
    p.add_argument('--team',type=int,choices=range(5))
    p.add_argument('--equalize',type=float,default=.5)
    p.add_argument('--svg',default='opportunity.svg')
    a=p.parse_args()
    if not 1<=a.start<=a.end<=WEEKS or not 0<=a.equalize<=1:
        p.error('require ordered weeks in [1, 104] and equalize in [0, 1]')
    m, full=generate(a.start,a.end,a.team)
    s=summarize(m,a.equalize)
    base=summarize(m,0)
    assert abs(gap(s['scenario'])-(1-a.equalize)*gap(base['standardized'])) < 1e-8
    assert np.array(s['actual_awarded']).sum() <= np.array(s['eligible']).sum() <= full[1]
    chart(a.svg,s,a.start,a.end,a.equalize)
    print(json.dumps(dict(full_facts=full[0],full_eligible_hours=full[1],full_awarded_hours=full[2],
       selected_facts=(a.end-a.start+1)*(WORKERS if a.team is None else WORKERS//5)*OFFERS,
       raw_gap_pp=round(gap(s['raw']),4), standardized_gap_pp=round(gap(s['standardized']),4),
       composition_pp=round(gap(s['raw'])-gap(s['standardized']),4),
       scenario_gap_pp=round(gap(s['scenario']),4),**s),indent=2))
if __name__=='__main__':
    main()
