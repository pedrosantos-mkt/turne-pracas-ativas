# Faturamento dos compradores (HubSpot annualrevenue) nas praças encerradas guardadas no cache antes de existir esse gráfico.
# Mesma regra do build.py: venda paga da Guru da praça, classe pelo CP da oferta; grava de volta no cache (roda uma vez por praça).
import json, os, re, collections, unicodedata, requests
from pracas import guru_da_praca, HUBSPOT_TOKEN, seguro
N = lambda s: unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper().replace(' ', '')
ORDEM = ['Menor que 100 mil por mês', '100 mil a 200 mil por mês', '200 mil a 499 mil por mês', '500 mil a 999 mil por mês',
  '1 milhão a 3 milhões por mês', '3 milhões a 6 milhões por mês', 'Maior que 6 milhões por mês', 'Sem resposta']
d = json.load(open('data.json')); TODAS = json.load(open('raw/pracas_todas.json'))
falta = [c for c in d['cidades'] if 'faturamento' not in c and c['code'] in TODAS]
if falta:
  g = [x for x in json.load(open('raw/guru.json')) if x['status'] == 'approved' and (x['payment']['total'] or 0) > 0]
  por = {c['code']: [x for x in g if guru_da_praca(x, TODAS[c['code']])] for c in falta}
  emails = sorted({(x['contact'].get('email') or '').lower().strip() for v in por.values() for x in v} - {''})
  fat = {}
  try:
    T = HUBSPOT_TOKEN()
    for i in range(0, len(emails), 100):
      r = requests.post('https://api.hubapi.com/crm/v3/objects/contacts/batch/read', headers={'Authorization': 'Bearer ' + T},
        json={'idProperty': 'email', 'properties': ['email', 'annualrevenue'], 'inputs': [{'id': e} for e in emails[i:i+100]]}, timeout=60)
      for c in r.json().get('results', []): fat[(c['properties'].get('email') or '').lower()] = c['properties'].get('annualrevenue')
  except Exception as e: print('HubSpot falhou:', seguro(e)); fat = None
  if fat is not None:
    for c in falta:
      fs = collections.defaultdict(collections.Counter)
      for x in por[c['code']]:
        P = N(x['product']['name'])
        O = N((x['product'].get('offer') or {}).get('name', '')) + '|' + N(x['items'][0]['name']) + '|' + N(x['checkout_url'].split('/pay/')[-1])
        if 'CORTESIA' in P or 'CORTESIA' in O: continue
        cls = 'qual' if re.search(r'CP[23]', O) else 'desq' if 'CP1' in O else 'semcp'
        fb = fat.get((x['contact'].get('email') or '').lower().strip()) or 'Sem resposta'
        fs[fb][cls] += 1; fs[fb]['vendas'] += 1
      c['faturamento'] = sorted([{'faixa': k, **v} for k, v in fs.items()], key=lambda r: ORDEM.index(r['faixa']) if r['faixa'] in ORDEM else 99)
      if TODAS[c['code']]['encerrada'] and os.path.exists(f"cache/pracas/{c['code']}.json"):
        json.dump(c, open(f"cache/pracas/{c['code']}.json", 'w'), ensure_ascii=False)
    json.dump(d, open('data.json', 'w'), ensure_ascii=False)
print(len(falta), 'praças sem faturamento dos compradores,', len(emails) if falta else 0, 'e-mails consultados')
