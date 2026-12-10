"""Refresh delivery navigation, registries and native APK metadata."""
import csv
import json
from pathlib import Path
from android_device import adb,PKG
from build_android_documents import TEAM,REQ

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'deliverables'
data={'date':'10.12.2026','platform':'Native Android APK','version':'1.1.0','team':TEAM,'requirements':REQ}
archive=ROOT/'docs/archive';archive.mkdir(exist_ok=True)
old=ROOT/'docs/project_data.json'
if not (archive/'project_data_web.json').exists():(archive/'project_data_web.json').write_bytes(old.read_bytes())
old.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'docs/android_project.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
e=json.loads((OUT/'evidence/android.json').read_text(encoding='utf-8'))
dump=adb('shell','dumpsys','package',PKG)
e['installed_version_details']=[line.strip() for line in dump.splitlines() if 'versionName=' in line or 'versionCode=' in line]
assert any('versionName=1.1.0' in x for x in e['installed_version_details'])
(OUT/'evidence/android.json').write_text(json.dumps(e,ensure_ascii=False,indent=2),encoding='utf-8')
video=json.loads((OUT/'evidence/video.json').read_text(encoding='utf-8'));video['apk_sha256']=e['apk_sha256']
(OUT/'evidence/video.json').write_text(json.dumps(video,ensure_ascii=False,indent=2),encoding='utf-8')
tasks=json.loads((ROOT/'docs/backlog.json').read_text(encoding='utf-8'))
links=json.loads((OUT/'evidence/github_tasks.json').read_text(encoding='utf-8'))
for x in links:
    t=next(t for t in tasks if t['id']==x['task']);x['state']='closed' if t['status']=='Выполнено' else 'open'
(OUT/'evidence/github_tasks.json').write_text(json.dumps(links,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'Tasks_import.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['ID','Title','Owner','Status','Hours planned','Due','Acceptance','Artifact'])
    for t in tasks:w.writerow([t['id'],t['title'],t['owner'],t['status'],t['hours'],t['due'],t['acceptance'],t['artifact']])
html='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EmissionProbe · Android APK</title><style>*{box-sizing:border-box}body{margin:0;background:#f2f6ef;color:#173c30;font:16px 'Segoe UI',sans-serif}header{background:#153d34;color:#dcebdd;padding:45px 7vw}header small{letter-spacing:3px;color:#afd5b6}h1{font-size:48px;margin:20px 0}main{max-width:1150px;margin:35px auto;padding:0 25px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}article{padding:27px;background:white;border:1px solid #d5e0d1;border-radius:12px}h2{font-size:24px}p{line-height:1.7;color:#64806a}a{color:#236342;text-underline-offset:4px}article a{display:inline-block;margin:12px 15px 0 0;font-weight:600}.note{background:#dfebda;padding:24px;border-radius:12px;margin:26px 0;line-height:1.8}code{background:white;padding:5px;border-radius:4px}</style>
<header><small>ПРОЕКТНО-ТЕХНОЛОГИЧЕСКИЙ СЕМИНАР / 10.12.2026</small><h1>EmissionProbe · Android</h1><p style="color:#c3d9c3">Нативный APK, проверенный на Android 15. Материалы по всем пяти заданиям.</p></header><main><div class="grid">
<article><h2>Установить приложение</h2><p>APK 1.1.0, debug-подпись. Проверены установка, расчёт, Room-история и Excel.</p><a href="EmissionProbe-1.1.0-debug.apk">Скачать APK ↗</a><a href="evidence/android.json">Протокол Android</a></article>
<article><h2>Итоговый отчёт</h2><p>20 страниц: концепция, план, требования, процесс, архитектура и конкретный вклад каждого участника в приложение.</p><a href="Итоговый_отчёт.docx">DOCX ↗</a><a href="Итоговый_отчёт.pdf">PDF</a></article>
<article><h2>12 слайдов</h2><p>Презентация об Android-приложении; реальные экраны APK и встроенное видео на слайде 10.</p><a href="Презентация_12_слайдов.pptx">PowerPoint ↗</a><a href="Презентация_12_слайдов.pdf">PDF</a></article>
<article><h2>Выступление</h2><p>Текст по каждому слайду, распределённый между участниками по их частям приложения.</p><a href="Текст_выступления.docx">DOCX ↗</a><a href="Текст_выступления.pdf">PDF</a></article>
<article><h2>Android-видео · 2:00</h2><p>Реальная запись экрана эмулятора: ввод, проверка, результат, сохранение, история и Excel.</p><a href="Демонстрация_MVP.mp4">Смотреть MP4 ↗</a><a href="Пример_расчёта.xlsx">Excel из Android</a></article>
<article><h2>ТЗ 1.0</h2><p>Требования, критерии, модель, условия и порядок приёмки Android-приложения.</p><a href="Техническое_задание_1.0.docx">DOCX ↗</a><a href="Техническое_задание_1.0.pdf">PDF</a></article>
</div><div class="note"><b>Установка через ADB</b><br><code>adb install -r EmissionProbe-1.1.0-debug.apk</code><br>После установки откройте EmissionProbe. В README репозитория приведён контрольный набор и порядок проверки.</div><p>16 JVM-тестов и 3 инструментальных теста прошли. Docker также собрал APK. Текущий динамический профиль — API 35; расширенная матрица устройств и профильная проверка методики выполняются отдельно.</p><p><a href="https://github.com/TheNody/EmissionProbe">Исходники, Docker и задачи проекта ↗</a></p></main></html>'''
(OUT/'НАЧАТЬ_ЗДЕСЬ.html').write_text(html,encoding='utf-8')
print('Native Android delivery refreshed.')
