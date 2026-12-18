import pickle,numpy as np,collections,sys
sys.path.insert(0,'/home/claude/archetype-foot')
exec(open('/tmp/comp/conv.py').read())
O=[o for o in pickle.load(open('/tmp/b2/F.pkl','rb')) if o['h'] is not None]
def per(j): return 'P1' if j<='2026-11-07' else 'P2' if j<='2026-11-28' else 'P3'
CIB=['dc_total_1.5|1N|plus','dc_total_1.5|N2|plus','dc_total_1.5|12|plus','dc_total_2.5|1N|plus','dc_total_2.5|1N|moins','dc_total_3.5|1N|moins','dc_total_3.5|N2|moins','dc_total_4.5|1N|moins','dc_total_4.5|N2|moins','dc_total_4.5|12|moins','dc_total_3.5|12|moins',
     'over_under_1.5|plus','over_under_2.5|plus','over_under_2.5|moins','over_under_3.5|moins','double_chance|1N','double_chance|N2','double_chance|12']
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0.0,0.0]))
for o in O:
    for l in CIB:
        g,i=l.split('|',1); c=(o['cotes'].get(g) or {}).get(i)
        if not c or c<1.26 or c>2.0: continue
        w=pred(g,i)(o['h'],o['a'])
        for b in ('tout','1,26-1,45','1,46-1,70','1,71-2,00'):
            if b!='tout' and not ((b=='1,26-1,45' and c<=1.45) or (b=='1,46-1,70' and 1.45<c<=1.70) or (b=='1,71-2,00' and c>1.70)): continue
            for p in (per(o['jour']),'saison'):
                a=agg[(l,b)][p]; a[0]+=1; a[1]+=w; a[2]+=1/c; a[3]+=(c-1) if w else -1
for (l,b),d in sorted(agg.items()):
    s=d['saison']
    if s[0]<40: continue
    print(f"{l:24} {b:10} saison {s[1]}/{s[0]} {s[1]/s[0]:.0%} (cote dit {s[2]/s[0]:.0%}) rend {s[3]/s[0]:+.0%} | "+' '.join(f"{p} {d[p][1]/d[p][0]:.0%}/{d[p][2]/d[p][0]:.0%} ({d[p][3]/d[p][0]:+.0%})" for p in ('P1','P2','P3') if d[p][0]))
