import pandas as pd, sys
from concurrent.futures import ProcessPoolExecutor
D=sys.argv[1]
def f(y):
    v=pd.read_csv(f"{D}/votacoes-{y}.csv",sep=";",encoding="utf-8-sig",dtype=str)
    t=pd.read_csv(f"{D}/votacoesVotos-{y}.csv",sep=";",encoding="utf-8-sig",dtype=str,usecols=["idVotacao"])
    n=v[(v.siglaOrgao=="PLEN")&v.id.isin(t.idVotacao)].drop_duplicates("id")
    return n.assign(ano=y,plen=(v.siglaOrgao=="PLEN").sum())
with ProcessPoolExecutor(4) as e: d=pd.concat(e.map(f,range(2019,2027)))
print("nominais",len(d),"registros PLEN",d.groupby("ano").plen.first().sum(),"dias distintos",d.data.nunique())
d=d.reset_index(drop=True); a=d.aprovacao.fillna("vazio"); print(a.value_counts(normalize=True).round(3).to_dict())
x=d.descricao.fillna("(vazia)").str.split().str[0].str.strip(".,")
print(pd.crosstab(x,a).sort_values("vazio" if "vazio" in set(a) else "1",ascending=False).head(14))
print(d[a.eq("vazio")].descricao.str[:130].sample(6,random_state=2).to_string())
print("ultimaApresentacao id 0/vazio:",d.ultimaApresentacaoProposicao_idProposicao.fillna("0").eq("0").mean().round(3))
