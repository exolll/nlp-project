import csv,collections
from pathlib import Path
def read(name):
 with Path(__file__).with_name(name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
r=read('ratings.csv')
assert len(r)==len({x['id'] for x in r})==83
for row in read('agreement.csv'):
 a,b=row['row'],row['column']
 c=collections.Counter((x[a],x[b]) for x in r)
 labels=['supported','partial','unsupported']
 for i in labels:
  for j in labels:assert c[i,j]==int(row[i+'_'+j])
 n=sum(c[i,i] for i in labels)
 e=sum(sum(x[a]==i for x in r)*sum(x[b]==i for x in r) for i in labels)
 k=round((83*n-e)/(83**2-e),3)
 assert k==float(row['unweighted_kappa']) and int(row['same'])==n and round(100*n/83,1)==float(row['percent'])
 print(a,b,n,k)
for x in r:assert bool(x['confirmed_followup'])==(len({x['A'],x['C'],x['Gemini']})>1)
s=[x for x in r if x['confirmed_followup']]
assert len(s)==33 and sum(int(x['truncation_note']) for x in s)==21 and all(x['confirmed_followup']==x['Gemini'] for x in s)
assert collections.Counter(x['confirmed_followup'] for x in s)==dict(supported=4,partial=21,unsupported=8)
print('33 follow-ups, 21 truncation notes')
