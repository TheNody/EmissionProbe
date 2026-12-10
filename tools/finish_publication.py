"""Create/update the reviewable PR; merge only via an explicit --merge call."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from github_project import api, REPO, ROOT

BRANCH='feature/TASK-05-portable-mvp'


def main():
    pulls=api(f'repos/{REPO}/pulls?state=all&head=TheNody:{BRANCH}')
    found=next((x for x in pulls if x['head']['ref']==BRANCH),None)
    title='EmissionProbe: проверенный Docker MVP и итоговый комплект по заданиям 1–5'
    body='''EmissionProbe получает запускаемый локальный браузерный контур: ввод параметров → валидация → расчёт → снимок SQLite → повторное открытие → настоящий XLSX. Явная модель dry-ideal-gas-v1 использует согласованные единицы; исходный Android сохранён отдельно.

Поставка: итоговый отчёт DOCX/PDF (32 страницы), ТЗ 1.0, презентация PPTX/PDF (12 слайдов, видео встроено в слайд 10), речь и MP4 2:25 с русской синтетической озвучкой. README, архитектура, пять ADR, аудит, реестры и протоколы находятся в репозитории.

Фактические проверки: 28 unit/API-тестов; Chrome-сценарий с ошибочным вводом, историей и скачиванием; отсутствие переполнения 390/1440 px; 20 измерений API, максимум около 13 мс; Docker healthy, UID 10001, read-only rootfs и сохранность снимка после force-recreate; Office открыл DOCX/PPTX/XLSX, PDF и встроенное видео проверены.

Границы: эта проверка относится к учебному браузерному прототипу. Независимое ревью другого участника (#12), экспертная проверка методики (#13), Android-приёмка (#14) и пользовательский пилот (#15) остаются открытыми. Согласование изменённых границ не выдаётся за состоявшийся факт. Новый комплект подготовлен в текущей рабочей сессии с помощью Codex; плановые роли не подменяют авторство.

Связанные задачи: #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11. История 2025 года сохранена; новая работа оформлена новыми содержательными коммитами 10.12.2026.
'''
    if not found:
        found=api(f'repos/{REPO}/pulls',{'title':title,'head':BRANCH,'base':'main','body':body,'draft':False})
    elif found['state']=='open':
        found=api(f'repos/{REPO}/pulls/{found["number"]}',{'title':title,'body':body},method='PATCH')
    sha=found['head']['sha']
    runs=api(f'repos/{REPO}/actions/runs?head_sha={sha}&per_page=20')
    evidence={'checked_at':datetime.now().astimezone().isoformat(),'pull_request':found['html_url'],'number':found['number'],
              'head_sha':sha,'state':found['state'],'runs':[{'name':r['name'],'url':r['html_url'],'status':r['status'],'conclusion':r['conclusion'],'head_sha':r['head_sha']} for r in runs['workflow_runs']]}
    if '--merge' in sys.argv and found['state']=='open':
        assert evidence['runs'] and all(r['conclusion']=='success' for r in evidence['runs']), 'CI is not complete and successful'
        result=api(f'repos/{REPO}/pulls/{found["number"]}/merge',{'sha':sha,'merge_method':'merge',
            'commit_title':'TASK-11: publish tested MVP and final project deliverables'},method='PUT')
        assert result.get('merged'),result
        evidence['merged']=True;evidence['merge_sha']=result['sha']
    (ROOT/'deliverables/evidence/publication.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(evidence,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
