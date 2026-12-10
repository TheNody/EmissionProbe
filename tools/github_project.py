"""Repository-only GitHub operations; credentials stay in memory, never logged."""
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = 'TheNody/EmissionProbe'


def credential():
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'never'}
    result = subprocess.run(['git', 'credential', 'fill'], cwd=ROOT, env=env,
                            input='protocol=https\nhost=github.com\n\n', text=True,
                            capture_output=True, timeout=15, check=True)
    values = dict(x.split('=', 1) for x in result.stdout.splitlines() if '=' in x)
    return values['password']


TOKEN = None


def api(path, payload=None, method=None):
    global TOKEN
    if TOKEN is None: TOKEN = credential()
    request = urllib.request.Request('https://api.github.com/'+path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Authorization': 'Bearer '+TOKEN, 'Accept':'application/vnd.github+json',
                 'Content-Type':'application/json', 'X-GitHub-Api-Version':'2022-11-28'}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response) if response.status != 204 else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'GitHub HTTP {e.code}: '+e.read().decode()[:250]) from None


def main():
    user = api('user')
    repo = api('repos/'+REPO)
    print(json.dumps({'user':user['login'],'push':repo.get('permissions',{}).get('push'),
                      'default_branch':repo['default_branch']},ensure_ascii=False))
    if '--tasks' not in sys.argv: return
    milestones = api(f'repos/{REPO}/milestones?state=all&per_page=100')
    titles = ['Концепция продукта','План проекта','Требования и ТЗ','План разработки',
              'Работающий прототип','Протестированный MVP','Кандидат на выпуск','Защита продукта']
    numbers = {}
    for i, title in enumerate(titles,1):
        name=f'КТ-{i} · {title}'
        found=next((m for m in milestones if m['title']==name),None)
        if not found:
            found=api(f'repos/{REPO}/milestones',{'title':name,'description':'Контрольная точка учебного проекта. Документальная готовность не равна официальной приёмке.',
                'due_on': ['2026-10-16','2026-10-30','2026-11-13','2026-11-27','2026-12-10','2026-12-20','2026-12-27','2027-01-10'][i-1]+'T20:59:59Z'})
        numbers[i]=found['number']
    tasks=json.loads((ROOT/'docs/backlog.json').read_text(encoding='utf-8'))
    status_colors={'Запланировано':'d9e3ed','Готово к выполнению':'a6d9c2','В работе':'f0ce84','На проверке':'b5a2dc','Выполнено':'4e9877','Заблокировано':'ca7867'}
    existing_labels=api(f'repos/{REPO}/labels?per_page=100')
    for label,color in status_colors.items():
        if not any(x['name']==label for x in existing_labels):
            api(f'repos/{REPO}/labels',{'name':label,'color':color,'description':'Статус технического бэклога'})
    existing=api(f'repos/{REPO}/issues?state=all&per_page=100')
    links=[]
    for t in tasks:
        title=f'[{t["id"]}] {t["title"]}'
        refs=[]
        for value in t['artifact'].split(';'):
            path=value.strip()
            if (ROOT/path).exists():
                refs.append(f'[{path}](https://github.com/{REPO}/blob/feature/TASK-05-portable-mvp/{quote(path)})')
        body=f'''Требования: {', '.join(t['requirements']) or 'Организационный результат'}
Контрольная точка: КТ-{t['milestone']}
Плановая зона ответственности: {t['owner']}. Назначение не подтверждает личное авторство реализации.
Оценка: {t['hours']} ч (плановая, фактическое время не измерялось).
Срок: {t['due']}
Зависимости: {', '.join(t['depends']) or 'Нет'}
Приоритет: {t['priority']}

Результат и критерий приёмки:
{t['acceptance']}

Подтверждение: `{t['artifact']}` в репозитории.
Ссылки на результаты: {'; '.join(refs) or 'Открытый результат: требуется выполнить приёмку.'}
Текущий статус: {t['status']}.
'''
        found=next((x for x in existing if x['title']==title),None)
        if not found:
            found=api(f'repos/{REPO}/issues',{'title':title,'body':body,'milestone':numbers[t['milestone']],'labels':[t['status']]})
        else:
            found=api(f'repos/{REPO}/issues/{found["number"]}',{'body':body,'milestone':numbers[t['milestone']],'labels':[t['status']]},method='PATCH')
        # Close only when this session has produced a checkable repository artifact.
        if t['status']=='Выполнено' and found['state']!='closed':
            found=api(f'repos/{REPO}/issues/{found["number"]}',{'state':'closed','state_reason':'completed'},method='PATCH')
        links.append({'task':t['id'],'issue':found['number'],'url':found['html_url'],'state':found['state']})
    (ROOT/'deliverables/evidence/github_tasks.json').write_text(json.dumps(links,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(links,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
