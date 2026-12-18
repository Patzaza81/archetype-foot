exec(open('/tmp/comp/conv.py').read())
NOMS={}
def add(n,f): NOMS[ens(f)]=n
for l in (0.5,1.5,2.5,3.5,4.5,5.5):
    add(f'plus de {l} buts',lambda h,a,l=l:h+a>l); add(f'moins de {l} buts',lambda h,a,l=l:h+a<l)
for l in (0.5,1.5,2.5):
    add(f'favori plus de {l} buts',lambda h,a,l=l:h>l); add(f'favori moins de {l} buts',lambda h,a,l=l:h<l)
    add(f'adversaire plus de {l} buts',lambda h,a,l=l:a>l); add(f'adversaire moins de {l} buts',lambda h,a,l=l:a<l)
add('favori gagne',lambda h,a:h>a); add('favori ou nul',lambda h,a:h>=a); add('pas de nul',lambda h,a:h!=a); add('adversaire ou nul',lambda h,a:a>=h); add('adversaire gagne',lambda h,a:a>h)
add('les deux marquent',lambda h,a:h>0 and a>0); add('les deux ne marquent pas',lambda h,a:not(h>0 and a>0))
for x in (1,2,3): add(f'favori gagne de {x+1} buts ou plus',lambda h,a,x=x:h-x>a); add(f'favori ne perd pas de plus de {x} but(s)',lambda h,a,x=x:h+x>a)
R={'favori gagne':lambda h,a:h>a,'favori ou nul':lambda h,a:h>=a,'pas de nul':lambda h,a:h!=a,'adversaire ou nul':lambda h,a:a>=h,'adversaire gagne':lambda h,a:a>h,'nul':lambda h,a:h==a}
for rn,rf in R.items():
    for l in (1.5,2.5,3.5,4.5):
        add(f'{rn} + plus de {l} buts',lambda h,a,rf=rf,l=l:rf(h,a) and h+a>l); add(f'{rn} + moins de {l} buts',lambda h,a,rf=rf,l=l:rf(h,a) and h+a<l)
    add(f'{rn} + les deux marquent',lambda h,a,rf=rf:rf(h,a) and h>0 and a>0); add(f'{rn} + les deux ne marquent pas',lambda h,a,rf=rf:rf(h,a) and not(h>0 and a>0))
add('nul',lambda h,a:h==a)
for x in (1,2,3): add(f'favori handicap −{x} (3 issues)',lambda h,a,x=x:h-x>a); add(f'nul handicap −{x}',lambda h,a,x=x:h-x==a); add(f'adversaire handicap +{x} (3 issues)',lambda h,a,x=x:h-x<a); add(f'favori handicap +{x} (3 issues)',lambda h,a,x=x:h+x>a); add(f'adversaire handicap −{x} (3 issues)',lambda h,a,x=x:a-x>h)
def nom(t): return NOMS.get(t,'?')
