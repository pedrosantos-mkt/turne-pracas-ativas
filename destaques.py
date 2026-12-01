from pracas import seguro
# Melhores criativos no geral: o mesmo criativo somado em todas as praças (nome sem a cidade).
# Aqui só busca a imagem grande (600 px) do anúncio que representa cada criativo do ranking — o ranking é feito na página.
# Roda depois do historico.py, com todas as praças (ativas e encerradas) no data.json. Se falhar, a página usa a miniatura.
import json, re, time, unicodedata, collections, requests
from pracas import META_TOKEN

MIN_SPEND, MIN_QUAL, TOP = 5000, 5, 12
TOK = re.compile(r'(CNE|MV|MQV|MDV|R\d+|PERP?|IMG|VD|FEED|STORY|STORIES|URG|AD\d+|\d{8}|PACK\d+)')

def chave(nome):
  n = re.sub(r'\s*[—-]\s*C[óo]pia.*$', '', nome or '')
  toks = [unicodedata.normalize('NFD', t).encode('ascii', 'ignore').decode().upper().strip() for t in re.findall(r'[^\[\]]+', n)]
  k = '|'.join(t for t in toks if TOK.fullmatch(t))
  return k or (nome or '')

def ranking(cidades):
  G = collections.defaultdict(lambda: {'spend': 0, 'qual': 0, 'best': None})
  for c in cidades:
    for r in c.get('criativos') or []:
      if 'spend' not in r: continue
      g = G[chave(r['nome'])]; g['spend'] += r['spend'] or 0; g['qual'] += r.get('qual') or 0
      if r.get('ad') and (not g['best'] or r['spend'] > g['best']['spend']): g['best'] = r
  L = [g for g in G.values() if g['spend'] >= MIN_SPEND and g['qual'] >= MIN_QUAL and g['best']]
  return [g['best']['ad'] for g in sorted(L, key=lambda g: g['spend'] / g['qual'])[:TOP]]

d = json.load(open('data.json'))
escopos = [d['cidades']] + [[c for c in d['cidades'] if c.get('ciclo') == ci] for ci in {c.get('ciclo') for c in d['cidades']}]
ids = {a for e in escopos for a in ranking(e)}
# melhores e piores criativos de cada praça (ativas e encerradas): imagem grande nos cartões.
# Mesma regra da página: mínimo de 1% do investimento (ao menos R$ 150); 5 melhores por CPA qualificado e 5 piores por CPA.
# O link da miniatura do Meta expira em alguns dias, então busca de novo a cada atualização.
for c in d['cidades']:
  mn = max(150, ((c.get('meta') or {}).get('spend') or 0) * 0.01)
  cr = [r for r in c.get('criativos') or [] if r.get('ad') and (r.get('spend') or 0) >= mn]
  cpa = lambda r: r['spend'] / r['ing'] if r.get('ing') else None
  cacq = lambda r: r['spend'] / r['qual'] if r.get('qual') else None
  best = sorted([r for r in cr if r.get('ing')], key=lambda r: (cacq(r) or 1e9, cpa(r)))[:5]
  worst = sorted([r for r in cr if r not in best], key=lambda r: -(cpa(r) if r.get('ing') else 1e9 + r['spend']))[:5]
  ids |= {r['ad'] for r in best + worst}
ids = sorted(ids)
T = META_TOKEN(); img = {}
for i in range(0, len(ids), 40):
  for a in range(4):
    try:
      r = requests.get('https://graph.facebook.com/v21.0/', params={'access_token': T, 'ids': ','.join(ids[i:i+40]),
        'fields': 'creative.thumbnail_width(600).thumbnail_height(600){thumbnail_url}'}, timeout=90).json()
      if 'error' in r: print(r['error'].get('message')); time.sleep(15 * (a + 1)); continue
      for k, v in r.items():
        u = (v.get('creative') or {}).get('thumbnail_url')
        if u: img[k] = u
      break
    except Exception as e: print(seguro(e)); time.sleep(10)
d['destaques_img'] = img
json.dump(d, open('data.json', 'w'), ensure_ascii=False)
print(len(ids), 'criativos (ranking + melhores e piores de cada praça),', len(img), 'imagens grandes')
