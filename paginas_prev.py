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
urls = sorted({p['nome'] for c in ativas for p in c.get('paginas') or [] if eh_url(p['nome'])})
velha = lambda f: not os.path.exists(f) or time.time() - os.path.getmtime(f) > 20 * 3600
faltam = [u for u in urls if velha(f"{PASTA}/{nome_arq(u)}.jpg")]
if faltam:
  try:
    r = subprocess.run(['node', 'captura.mjs', PASTA, *faltam], capture_output=True, text=True, timeout=60 + 40 * len(faltam))
    print(r.stdout.strip()[-400:], r.stderr.strip()[-300:])
  except Exception as e: print('captura falhou:', str(e)[:200])

os.makedirs('site/prev', exist_ok=True)
for f in glob.glob(f'{PASTA}/*.jpg'): shutil.copy2(f, 'site/prev/')
tem = {os.path.basename(f) for f in glob.glob(f'{PASTA}/*.jpg')}
d['prev_pag'] = {p['nome']: f"prev/{nome_arq(p['nome'])}.jpg" for c in d['cidades'] for p in c.get('paginas') or []
                 if eh_url(p['nome']) and f"{nome_arq(p['nome'])}.jpg" in tem}
json.dump(d, open('data.json', 'w'), ensure_ascii=False)
print(len(urls), 'páginas ativas,', len(faltam), 'capturadas agora,', len(d['prev_pag']), 'com preview')
