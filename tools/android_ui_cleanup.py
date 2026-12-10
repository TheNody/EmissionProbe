"""Normalize native result labels after adopting the documented flow model."""
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]/'app/src/main/java'
for path in root.rglob('*.kt'):
    text=path.read_text(encoding='utf-8')
    if path.name not in ['ExternalResultScreen.kt','ExternalCalcScreen.kt','HistoryCard.kt']:continue
    lines=[]
    for line in text.splitlines():
        if 'ResultText(' in line and re.search(r'\.(?:aspUsl|result|aspUsl1|duslov1|vibrNak|dreal|vsp2|calculatedTip|tipSize)\b',line):continue
        line=line.replace('Идеальный d','Максимальный d при 20 л/мин').replace('Vp выбранного','Расход выбранного, л/мин').replace('Σ отклонений','Дисперсия среднего').replace('Первый подходящий','Подобранный наконечник, мм')
        lines.append(line)
        if path.name=='ExternalResultScreen.kt' and 'ResultText("Расход выбранного' in line:
            lines.append('                            ResultText("Подобранный наконечник, мм", "%.2f".format(it.firstSuitableDiameter))')
            lines.append('                            if (it.firstSuitableDiameter == 0.0) Text("Нет подходящего наконечника при пределе 20 л/мин", color = MaterialTheme.colorScheme.error)')
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
