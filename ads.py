from pracas import seguro
# URL de destino e insights por anúncio (consulta única na conta, filtrada pelas campanhas das praças)
import requests, json, time, collections
from pracas import META_TOKEN
T=META_TOKEN(); ACT='act_171474008015977'
ins=json.load(open('raw/ins.json')); ids=list(ins)
def get(path,p,base=None,tentativas=3):
  """Pagina uma consulta; devolve None se o Meta recusar depois das tentativas."""
  out=[]; url=f'https://graph.facebook.com/v21.0/{base or ACT}/{path}'; p={**p,'access_token':T}
  while url:
    for a in range(tentativas):
      try:
        r=requests.get(url,params=p,timeout=120).json()
        if 'error' not in r: break
        print(r['error'].get('message')); time.sleep(10*(a+1))
      except Exception as e: print(seguro(e)); time.sleep(10); r={'error':str(e)}
    if 'error' in r: return None
    out+=r.get('data',[]); url=r.get('paging',{}).get('next'); p=None
  return out
filtro=lambda ch: json.dumps([{'field':'campaign.id','operator':'IN','value':ch}])
ads=[];st=[]
CAMPOS_AD='id,name,adset_id,campaign_id,preview_shareable_link,creative{instagram_permalink_url,asset_feed_spec{link_urls},object_story_spec{link_data{link},video_data{call_to_action}}}'
CAMPOS_INS='ad_id,campaign_id,spend,impressions,inline_link_clicks,actions'
for i in range(0,len(ids),15):
  ch=ids[i:i+15]
  a=get('ads',{'limit':300,'filtering':filtro(ch),'fields':CAMPOS_AD})
  s_=get('insights',{'level':'ad','date_preset':'maximum','limit':500,'filtering':filtro(ch),'fields':CAMPOS_INS})
  if a is None or s_ is None:
    # o Meta recusou o lote: busca campanha a campanha
    print('lote recusado, buscando campanha a campanha')
    a=[];s_=[]
    for cid in ch:
      a+=get('ads',{'limit':200,'fields':CAMPOS_AD},base=cid,tentativas=5) or []
      s_+=get('insights',{'level':'ad','date_preset':'maximum','limit':500,'fields':CAMPOS_INS},base=cid,tentativas=5) or []
  ads+=a; st+=s_
# anúncio com gasto que veio sem os dados (nome, prévia, link): acontece quando o Meta limita as chamadas no meio da coleta.
# Busca de novo pelo id, esperando o limite passar; se o limite não passar, para aqui e nada é publicado (fica o painel anterior),
# porque sem o nome o criativo apareceria na página como um número.
LIMITE=lambda e: e.get('code') in (4,17,32,613,80000,80003,80004) or 'too many calls' in str(e.get('message','')).lower()
def por_id(lote):
  """dados dos anúncios pelo id; None se o Meta estiver limitando; {} se a consulta for recusada por outro motivo"""
  for t in range(6):
    try: r=requests.get('https://graph.facebook.com/v21.0/',params={'access_token':T,'ids':','.join(lote),'fields':CAMPOS_AD},timeout=120).json()
    except Exception as e: print(seguro(e)); time.sleep(20); continue
    if 'error' not in r: return r
    print(r['error'].get('message'))
    if not LIMITE(r['error']): return {}
    time.sleep(60*(t+1))
  return None
tem={a['id'] for a in ads}
falta=sorted({r['ad_id'] for r in st if float(r.get('spend') or 0)>0 and r['ad_id'] not in tem})
if falta:
  print(len(falta),'anúncios com gasto vieram sem nome; buscando pelo id')
  for i in range(0,len(falta),40):
    lote=falta[i:i+40]; r=por_id(lote)
    if r=={}:   # algum id do lote não existe mais (anúncio apagado): tenta um a um e segue sem os que faltarem
      r={}
      for x in lote:
        y=por_id([x])
        if y is None: r=None; break
        r.update(y)
    if r is None: raise SystemExit('o Meta limitou as chamadas e há anúncios com gasto sem nome; nada é publicado')
    ads+=[v for v in r.values() if isinstance(v,dict) and v.get('id') and v.get('campaign_id')]
  tem={a['id'] for a in ads}
  print('ficaram sem dados:',sum(1 for x in falta if x not in tem))
res={cid:{'ads':[],'ins':[]} for cid in ids}
for a in ads: res.setdefault(a['campaign_id'],{'ads':[],'ins':[]})['ads'].append(a)
for r in st: res.setdefault(r['campaign_id'],{'ads':[],'ins':[]})['ins'].append(r)
# conferência: gasto por anúncio tem que bater com o gasto das campanhas
gasto_ads=sum(float(r['spend']) for r in st)
gasto_camp=sum(float(x['spend']) for v in ins.values() for x in (v['total'] or []))
print(len(ads),'anúncios',len(st),'linhas', round(gasto_ads),'x',round(gasto_camp))
if abs(gasto_ads-gasto_camp)>max(50,gasto_camp*0.01): raise SystemExit('gasto por anúncio não bate com o das campanhas')
json.dump(res,open('raw/ads.json','w'))
