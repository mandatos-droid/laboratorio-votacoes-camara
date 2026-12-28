import pandas as pd, sys, re
D=sys.argv[1]
R=lambda n,y,**k: pd.read_csv(f"{D}/{n}-{y}.csv",sep=";",encoding="utf-8-sig",dtype=str,on_bad_lines="warn",**k)
rows=[];allv=[]
for y in range(2019,2027):
    v=R("votacoes",y); vt=R("votacoesVotos",y); o=R("votacoesOrientacoes",y)
    p=v[v.siglaOrgao=="PLEN"].drop_duplicates("id")
    vt=vt[vt.idVotacao.isin(p.id)].copy()
    dup=vt.duplicated(["idVotacao","deputado_id"]).sum()
    vt=vt.drop_duplicates(["idVotacao","deputado_id"])
    vt["ano"]=y
    n=vt.groupby("idVotacao").size()
    nom=p[p.id.isin(n.index)]
    sn=vt[vt.voto.isin(["Sim","Não"])].copy()
    g=sn.assign(s=sn.voto.eq("Sim")).groupby("idVotacao").s.mean()
    sn["pm"]=sn.groupby(["idVotacao","deputado_siglaPartido"]).voto.transform(lambda s:s.mode()[0])
    o=o[o.idVotacao.isin(nom.id)]
    gov=o[o.siglaBancada.str.strip().str.lower().isin(["governo","gov."])].drop_duplicates("idVotacao").set_index("idVotacao").orientacao
    sn["gov"]=sn.idVotacao.map(gov)
    op=o.assign(b=o.siglaBancada.str.upper().str.strip()).drop_duplicates(["idVotacao","b"]).set_index(["idVotacao","b"]).orientacao
    sn["ori"]=pd.Series(list(zip(sn.idVotacao,sn.deputado_siglaPartido.str.upper())),index=sn.index).map(op.to_dict())
    k=sn[sn.ori.isin(["Sim","Não"])]; kg=sn[sn.gov.isin(["Sim","Não"])]
    q=lambda x:round(100*x,1)
    rows.append(dict(ano=y,plen=len(p),nominais=len(nom),votos=len(vt),dup=dup,mediana=n.median(),simDep=q(sn.voto.eq("Sim").mean()),aprov=q(nom.aprovacao.eq("1").mean()),aprovNA=int(nom.aprovacao.isna().sum()),apertadas=q(((g>.4)&(g<.6)).mean()),segueGov=q((kg.voto==kg.gov).mean()),covPart=q(len(k)/len(sn)),seguePart=q((k.voto==k.ori).mean()),maioriaPart=q((sn.voto==sn.pm).mean()),comOri=q(nom.id.isin(o.idVotacao).mean()),datas=nom.data.nunique(),fim=nom.data.max()))
    allv.append(vt.voto.value_counts())
pd.set_option("display.width",250,"display.max_columns",40)
print(pd.DataFrame(rows).to_string(index=False)); print(pd.concat(allv).groupby(level=0).sum())
print(o.siglaBancada.value_counts().head(45).to_dict())
print(nom.descricao.str[:110].sample(12,random_state=1).to_string())
