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
# criativos de cada praça (ativas e encerradas) que podem aparecer no quadro "Melhores e piores criativos": imagem grande nos cartões.
# O quadro tem filtro por critério (CPA qualificado, investimento, CTR) e por formato (estático, vídeo), então qualquer criativo
# acima do mínimo pode entrar: 1% do investimento da praça (ao menos R$ 150), a mesma regra da página.
# O link da miniatura do Meta expira em alguns dias, então busca de novo a cada atualização.
for c in d['cidades']:
  mn = max(150, ((c.get('meta') or {}).get('spend') or 0) * 0.01)
  ids |= {r['ad'] for r in c.get('criativos') or [] if r.get('ad') and (r.get('spend') or 0) >= mn}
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
print(len(ids), 'criativos (ranking geral + os do quadro de cada praça),', len(img), 'imagens grandes')
