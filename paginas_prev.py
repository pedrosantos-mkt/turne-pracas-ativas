# Preview das páginas: primeira dobra no celular (390×844) de cada página das praças ativas (até 3 dias depois do evento).
# Guarda em cache/prev/ (cache do Actions) e refaz uma vez por dia; praça encerrada fica com a última captura.
# Copia tudo para site/prev/ e grava em data.json o mapa página → imagem. Se a captura falhar, o painel segue sem preview.
import json, os, re, glob, time, shutil, subprocess, datetime as dt

PASTA = 'cache/prev'
os.makedirs(PASTA, exist_ok=True)
nome_arq = lambda u: re.sub(r'[^a-z0-9.-]+', '_', re.sub(r'^https?://', '', u), flags=re.I)
eh_url = lambda u: bool(re.match(r'^(https?://)?[a-z0-9-]+(\.[a-z0-9-]+)+(/|$)', u or '', re.I))

d = json.load(open('data.json'))
hoje = dt.date.today()
ativas = [c for c in d['cidades'] if dt.date.fromisoformat(c['evento']) >= hoje - dt.timedelta(days=3)]
urls_at = sorted({p['nome'] for c in ativas for p in c.get('paginas') or [] if eh_url(p['nome'])})
urls_todas = sorted({p['nome'] for c in d['cidades'] for p in c.get('paginas') or [] if eh_url(p['nome'])})
arq = lambda u: f"{PASTA}/{nome_arq(u)}.jpg"
velha = lambda f: not os.path.exists(f) or time.time() - os.path.getmtime(f) > 20 * 3600
# ativas: foto nova uma vez por dia · encerradas: só a primeira vez (a página pode ter mudado ou saído do ar depois)
faltam = [u for u in urls_at if velha(arq(u))] + [u for u in urls_todas if u not in urls_at and not os.path.exists(arq(u))]
if faltam:
  def rodar(lista, N=3):
    partes = [lista[i::N] for i in range(N) if lista[i::N]]; ps = []
    for pt in partes:
      ps.append(subprocess.Popen(['node', 'captura.mjs', PASTA, *pt], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)); time.sleep(3)
    for pr, pt in zip(ps, partes):
      try: out, _ = pr.communicate(timeout=120 + 30 * len(pt)); print(out.strip()[-300:])
      except subprocess.TimeoutExpired: pr.kill(); print('captura demorou demais; segue com o que já tem')
  try:
    rodar(faltam)
    resto = [u for u in faltam if not os.path.exists(arq(u)) or velha(arq(u))]
    if resto: print(len(resto), 'sem captura, tentando de novo'); rodar(resto, 2)
  except Exception as e: print('captura falhou:', str(e)[:200])
urls = urls_at

os.makedirs('site/prev', exist_ok=True)
for f in glob.glob(f'{PASTA}/*.jpg'): shutil.copy2(f, 'site/prev/')
tem = {os.path.basename(f) for f in glob.glob(f'{PASTA}/*.jpg')}
d['prev_pag'] = {p['nome']: f"prev/{nome_arq(p['nome'])}.jpg" for c in d['cidades'] for p in c.get('paginas') or []
                 if eh_url(p['nome']) and f"{nome_arq(p['nome'])}.jpg" in tem}
json.dump(d, open('data.json', 'w'), ensure_ascii=False)
print(len(urls_at), 'páginas ativas,', len(urls_todas), 'no ano,', len(faltam), 'para capturar,', len(d['prev_pag']), 'com preview')
