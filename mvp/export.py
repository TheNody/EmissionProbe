"""Small dependency-free XLSX export, with typed numeric cells and safe strings."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape


def xlsx(record):
    inp = record["input"]
    rows = [["EmissionProbe", "Расчёт параметров отбора"],
            ["Название", inp["title"]], ["ID", record["id"]],
            ["Дата", record["created_at"]], ["Модель", record["method"]],
            ["Режим", inp["mode"]], ["Форма", inp["shape"]],
            ["Эквивалентный диаметр, м", record["equivalent_diameter"]],
            ["Площадь, м²", record["area"]], ["L/De", record["length_ratio"]],
            ["Средняя скорость, м/с", record["average_speed"]],
            ["Выборочное СКО, м/с", record["standard_deviation"]],
            ["Расход в газоходе, м³/ч", record["gas_flow_m3_h"]],
            ["Patm, Па", inp["patm"]], ["Pгаз избыточное, Па", inp["pg"]],
            ["Разрежение, Па", inp["dp"]], ["Tгаз, °C", inp["tg"]],
            ["Tрасходомер, °C", inp["tm"]], ["Ограничение, л/мин", inp["limit"]],
            ["Скорости, м/с", "; ".join(map(str, inp["speeds"]))],
            ["Прямой участок, м", inp["length"]]]
    rows.extend([[k + ", м", inp[k]] for k in ("diameter", "a", "b") if k in inp])
    rows += [["Выбранный наконечник, мм", record["selected"]["diameter"] if record["selected"] else "Не найден"],
             ["Область применения", record["scope"]],
             ["Предупреждения", "; ".join(record["warnings"])], [],
             ["Наконечник, мм", "Расход, л/мин", "В пределах насоса"]]
    rows.extend([[x["diameter"], x["flow"], "Да" if x["suitable"] else "Нет"] for x in record["candidates"]])
    xmlrows = []
    for i, row in enumerate(rows, 1):
        cells = []
        for j, value in enumerate(row):
            ref = f"{chr(65+j)}{i}"
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                # Inline strings cannot become formulas, even when starting with = + - @.
                clean = ''.join(c for c in str(value) if ord(c) >= 32 or c in '\t\n\r')
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(clean)}</t></is></c>')
        xmlrows.append(f'<row r="{i}">'+''.join(cells)+'</row>')
    ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    files = {
        '[Content_Types].xml': '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        '_rels/.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="EmissionProbe" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': f'<worksheet xmlns="{ns}"><cols><col min="1" max="1" width="37" customWidth="1"/><col min="2" max="2" width="80" customWidth="1"/><col min="3" max="3" width="25" customWidth="1"/></cols><sheetData>{"".join(xmlrows)}</sheetData></worksheet>'}
    out = BytesIO()
    with ZipFile(out, 'w', ZIP_DEFLATED) as z:
        for path, content in files.items():
            z.writestr(path, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+content)
    return out.getvalue()
