import csv,re,glob,os,datetime as D,collections,pickle,unicodedata
rows=lambda f:csv.DictReader(open('eng/data-raw/'+f,encoding='utf-8',errors='replace'))
def norm(s): 
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower(); s=re.sub(r'\b(fc|afc|town|city|united|the)\b' if 0 else r'\b(fc|afc)\b','',s); return re.sub(r'[^a-z0-9]+',' ',s).strip()
# championnats : (pays, saison, equipe) -> tier, liste (date, dom, m, e)
H=collections.defaultdict(list);T={}
def ligue(p,s,d,h,a,x,y,t):
    H[p,s,h].append((d,1,x,y));H[p,s,a].append((d,0,y,x));T[p,s,h]=T[p,s,a]=t
cup=[]
def dt(s): return D.date.fromisoformat(s)
for f in('england.csv','england5.csv'):
    for r in rows(f):
        if r['Date'] in('NA',''):continue
        s=int(r['Season'])
        if s>=1992: ligue('EN',s,dt(r['Date']),norm(r['home']),norm(r['visitor']),int(r['hgoal']),int(r['vgoal']),int(r['tier']))
for f in('facup.csv','leaguecup.csv'):
    for r in rows(f):
        if not r['Date'] or r['Date']=='NA' or int(r['Season'])<1992 or r['hgoal'] in('NA','') : continue
        if r.get('neutral')=='yes' or r['round'].lower() in('final','semi-final','s'): continue
        x,y=int(r['hgoal']),int(r['vgoal'])
        if r['aet'] not in('NA','',None): x=y=min(x,y)
        cup.append(('EN',f[:-4],int(r['Season']),dt(r['Date']),norm(r['home']),norm(r['visitor']),x,y))
MO={m:i+1 for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
SC=re.compile(r'(\d+)-(\d+)')
def of(path,s):
    d=None
    for l in open(path,encoding='utf-8'):
        l=l.rstrip('\n').split('##')[0]
        m=re.match(r'\s*\[?(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\s+([A-Z][a-z]{2})[a-z]*[ /](\d+)(?:\s+(\d{4}))?',l)
        if m and m[2] in MO:
            mo=MO[m[2]];y=s+(mo<7)
            try:d=D.date(y,mo,int(m[3]))
            except ValueError:pass
            continue
        if d is None or not SC.search(l) or l.lstrip().startswith(('#','=','(')):continue
        t=re.sub(r'^\s*(\d\d[:.]\d\d)?\s+','',l)
        if ' v ' in t:                        # A v B score
            m=re.match(r'(.+?)\s+v\s+(.+?)\s{2,}(.*\d+-\d+.*)$',t) or re.match(r'(.+?)\s+v\s+(.+?)\s+(\d+-\d+.*)$',t)
            if not m:continue
            h,a,sc=m[1],m[2],m[3]
        else:
            m=re.match(r'(.+?)\s{2,}(\d+-\d+.*?)\s{2,}(\S.*)$',t)
            if not m:continue
            h,sc,a=m[1],m[2],m[3]
        aet='a.e.t' in sc or 'aet' in sc
        if aet:
            q=re.search(r'a\.?e\.?t\.?\s*\(([^)]*)\)',sc)
            z=SC.search(q[1]) if q else None
            if not z:continue
        else: z=SC.search(sc)
        yield d,norm(h),norm(re.sub(r'\s*[\[(@].*$','',a)),int(z[1]),int(z[2])
for p,root in(('DE','de'),('EN2','en')):
    for dd in sorted(glob.glob(root+'/20*')):
        s=int(os.path.basename(dd)[:4])
        if s<2010 or s>2025 or p=='EN2' and s<2019: continue
        for f in sorted(os.listdir(dd)):
            if f.endswith('-full.txt') or not f.endswith('.txt'):continue
            if f[0].isdigit():
                for d,h,a,x,y in of(f'{dd}/{f}',s): ligue(p,s,d,h,a,x,y,int(f[0]))
            elif f in('cup.txt','facup.txt','eflcup.txt'):
                for d,h,a,x,y in of(f'{dd}/{f}',s): cup.append((p,f[:-4],s,d,h,a,x,y))
M=[];rej=collections.Counter()
for p,c,s,d,h,a,x,y in cup:
    A,B=H.get((p,s,h)),H.get((p,s,a))
    if not A or not B: rej[p,'club hors divisions']+=1;continue
    ha=[(m,e) for dd,l,m,e in A if l and dd<d];aa=[(m,e) for dd,l,m,e in B if not l and dd<d]
    if len(ha)<4 or len(aa)<4: rej[p,'<4']+=1;continue
    M.append(dict(p=p[:2],src=p,cup=c,s=s,d=d,h=h,a=a,x=x,y=y,th=T[p,s,h],ta=T[p,s,a],H=ha,A=aa))
if __name__=='__main__':
    pickle.dump(M,open('m.pkl','wb'));print(len(M),rej)
    print(collections.Counter((m['src'],m['ta']-m['th']) for m in M)); print(collections.Counter((m['src'],m['s']) for m in M if m['src']!='EN'))
    c=collections.Counter((k[0],k[1],v) for k,v in T.items());print({k:v for k,v in c.items() if k[0]!='EN' and k[1] in(2012,2019,2023)}, {k:v for k,v in c.items() if k[0]=='EN' and k[1] in(1995,2010)})
