import pandas as pd, sys
from concurrent.futures import ProcessPoolExecutor
D=sys.argv[1]
def f(y):
    v=pd.read_csv(f"{D}/votacoes-{y}.csv",sep=";",encoding="utf-8-sig",dtype=str)
    t=pd.read_csv(f"{D}/votacoesVotos-{y}.csv",sep=";",encoding="utf-8-sig",dtype=str,usecols=["idVotacao","dataHoraVoto","voto","deputado_id","deputado_siglaPartido"])
    p=v[v.siglaOrgao=="PLEN"].drop_duplicates("id")
    t=t[t.idVotacao.isin(p.id)].drop_duplicates(["idVotacao","deputado_id"])
    t=t.merge(p[["id","data","dataHoraRegistro"]],left_on="idVotacao",right_on="id")
    t["ano"]=y
    return t
with ProcessPoolExecutor(4) as e: t=pd.concat(e.map(f,range(2019,2027)),ignore_index=True)
# (a) partido no arquivo é histórico?
n=t.groupby("deputado_id").deputado_siglaPartido.nunique()
print("deputados:",len(n),"com >1 sigla ao longo do tempo:",(n>1).sum())
# (b) composição por votação, sobre 513 cadeiras
c=t.groupby(["ano","idVotacao"]).voto.value_counts().unstack(fill_value=0)
c["semreg"]=513-c.sum(axis=1)
m=(c.groupby("ano").mean()/513*100).round(1); print(m.to_string())
print("votações com >513 registros:",(c.semreg<0).sum(),"min registros:",int((513-c.semreg).min()))
# (c) várias votações no mesmo dia / posição na sequência
d=t.drop_duplicates("idVotacao"); k=d.groupby("data").size()
print("votações/dia: mediana",k.median(),"p90",k.quantile(.9),"max",k.max(),"| % das votações que não são a 1ª do dia:",round(100*(1-len(k)/len(d)),1))
# (d) horário do voto vs registro da votação
x=(pd.to_datetime(t.dataHoraRegistro,errors="coerce")-pd.to_datetime(t.dataHoraVoto,errors="coerce")).dt.total_seconds()/60
print("dataHoraVoto vazio %:",round(100*t.dataHoraVoto.isna().mean(),2),"| registro - voto (min) p5/p50/p95:",x.quantile([.05,.5,.95]).round(1).tolist())
# (e) voto idêntico ao da votação anterior do mesmo dia (sinal intra-dia)
s=t[t.voto.isin(["Sim","Não"])].sort_values(["deputado_id","dataHoraRegistro"])
prev=s.groupby(["deputado_id","data"]).voto.shift(); ok=prev.notna()
print("repete o voto anterior do mesmo dia %:",round(100*(s.voto[ok]==prev[ok]).mean(),1),"cobertura %:",round(100*ok.mean(),1))
