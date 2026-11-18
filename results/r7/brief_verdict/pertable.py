import json, sys
B='/home/user/Netlist2Schematic/runs/r7_594528a4/dev/'
arms={'b2':'draft_only','b1':'draft_only-briefv1','nb':'draft_only-nobrief'}
TERMS=["tau_x_abs","tau_y_pos","row_ari","col_ari","orient_inv","pair_recall","port_side","label_f1"]
R={}
for k,a in arms.items():
    for l in open(B+a+'.jsonl'):
        r=json.loads(l); R.setdefault(r['pair'],{})[k]=r
rows=[]
for p,d in R.items():
    dn={k:d[k]['df_named'] for k in arms}
    assert all(dn[k]['dfx_version']==2 for k in arms)
    rows.append((dn['b2']['DF_X']-dn['nb']['DF_X'],p,dn))
rows.sort(reverse=True)
print('pair            b2     b1     nb    b2-nb  b1-nb | term diffs b2-nb')
for diff,p,dn in rows:
    td=' '.join(f"{t[:6]}={(dn['b2'].get(t) or 0)-(dn['nb'].get(t) or 0):+.2f}" for t in TERMS if dn['b2'].get(t) is not None and dn['nb'].get(t) is not None and abs((dn['b2'].get(t))-(dn['nb'].get(t)))>1e-6)
    print(f"{p:15s} {dn['b2']['DF_X']:.3f} {dn['b1']['DF_X']:.3f} {dn['nb']['DF_X']:.3f} {diff:+.3f} {dn['b1']['DF_X']-dn['nb']['DF_X']:+.3f} | {td}")
json.dump({p:{k:{t:dn[k].get(t) for t in TERMS+['DF_X','label_tp','label_fp','label_fn','n_port_nets','crossings_cand','crossings_ref','labels_cand','labels_ref']} for k in dn} for _,p,dn in rows}, open(sys.argv[1],'w'),indent=1)
