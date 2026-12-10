"""Update existing project issues to the native APK implementation and evidence."""
import json
from pathlib import Path
from urllib.parse import quote
from github_project import api,REPO,ROOT

artifacts={
 'TASK-04':'docs/ARCHITECTURE.md', 'TASK-05':'app/src/main/java/com/calculation/tipcalculation/presentation/ui',
 'TASK-06':'app/src/main/java/com/calculation/tipcalculation/domain/usecase',
 'TASK-07':'app/src/main/java/com/calculation/tipcalculation/data/local',
 'TASK-08':'app/src/main/java/com/calculation/tipcalculation/domain/usecase/external/export_excel',
 'TASK-09':'Dockerfile', 'TASK-10':'deliverables/evidence/android.json',
 'TASK-11':'deliverables', 'TASK-14':'deliverables/EmissionProbe-1.1.0-debug.apk'}
checks={
 'TASK-04':'MVVM, Clean Architecture, Hilt, Room и MediaStore описаны в контексте Android APK.',
 'TASK-05':'Нативные Compose-формы, переходы и отображение результата проверены на Android API 35.',
 'TASK-06':'JVM-эталоны расхода, статистики и геометрии проходят; результат подтверждён в APK.',
 'TASK-07':'История Room сохраняет ввод и результат после force-stop и adb install -r.',
 'TASK-08':'APK создаёт XLSX в Downloads/TipReports; файл извлечён из Android и открыт в Excel.',
 'TASK-09':'Docker собирает Android-проект и экспортирует APK; контейнерная сборка пройдена.',
 'TASK-10':'16 JVM-тестов и 3 instrumented tests пройдены; ADB-сценарий проверяет ошибку, расчёт, историю и Excel.',
 'TASK-11':'Нативный отчёт, ТЗ, 12 слайдов с Android-видео и конкретным вкладом пяти участников, речь и APK.',
 'TASK-14':'APK 1.1.0 собран, установлен, запущен и проверен на Android 15/API 35; контрольная сумма и протоколы сохранены.'}


def main():
    tasks=json.loads((ROOT/'docs/backlog.json').read_text(encoding='utf-8'))
    ids={x['task']:x['issue'] for x in json.loads((ROOT/'deliverables/evidence/github_tasks.json').read_text(encoding='utf-8'))}
    for t in tasks:
        if t['id'] in artifacts:
            t['artifact']=artifacts[t['id']];t['acceptance']=checks[t['id']]
        if t['id']=='TASK-07':t['title']='Room-история Android и повторное открытие'
        if t['id']=='TASK-09':t['title']='Docker-сборка Android APK'
        if t['id']=='TASK-14':t['status']='Выполнено';t['due']='2026-12-10'
        body=f"""Требования: {', '.join(t['requirements']) or 'Организационный результат'}
Компонент: нативное Android-приложение EmissionProbe.
Ответственный: {t['owner']}.
Оценка: {t['hours']} плановых часов; срок: {t['due']}.
Зависимости: {', '.join(t['depends']) or 'Нет'}.
Статус: {t['status']}.

Критерий и результат: {t['acceptance']}

Подтверждение: `{t['artifact']}`.
[Результаты Android-итерации](https://github.com/{REPO}/tree/feature/TASK-14-android-apk/{quote(t['artifact'])})
Вклад в приложение: архитектура и сборка — Додонов; расчёты — Игнашев; UI — Солдаткин; Room/Excel — Чекмарёв; тестирование — Быконя.
"""
        payload={'title':f'[{t["id"]}] {t["title"]}','body':body,'labels':[t['status']]}
        if t['status']=='Выполнено':payload.update(state='closed',state_reason='completed')
        api(f'repos/{REPO}/issues/{ids[t["id"]]}',payload,method='PATCH')
    (ROOT/'docs/backlog.json').write_text(json.dumps(tasks,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Updated existing issues for Android; TASK-14 completed.')


if __name__=='__main__':main()
