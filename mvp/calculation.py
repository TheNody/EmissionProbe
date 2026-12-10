"""Dry ideal-gas continuity model; SI inputs, millimetre nozzles, l/min output.

This explicitly versioned engineering model is not a certified sampling method.
No numerical constants or questionable tables from the legacy APK are reused.
"""
import math
from statistics import mean, stdev

METHOD = "dry-ideal-gas-v1"


class ValidationError(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def number(value, field, low=None, high=None):
    if isinstance(value, bool):
        raise ValidationError(field, "Укажите число, а не логическое значение.")
    try:
        n = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValidationError(field, "Укажите корректное число.") from None
    if not math.isfinite(n) or (low is not None and n < low) or (high is not None and n > high):
        raise ValidationError(field, f"Допустимый диапазон: {low} … {high}.")
    return n


def numbers(value, field, low, high):
    if not isinstance(value, list) or not 1 <= len(value) <= 100:
        raise ValidationError(field, "Введите от 1 до 100 чисел.")
    return [number(v, field, low, high) for v in value]


def calculate(data):
    if not isinstance(data, dict):
        raise ValidationError("body", "Ожидается объект JSON.")
    title = data.get("title", "Демонстрационный расчёт")
    if not isinstance(title, str) or not title.strip() or len(title) > 120:
        raise ValidationError("title", "Название: от 1 до 120 символов.")
    mode = data.get("mode", "external")
    if mode not in ("external", "internal"):
        raise ValidationError("mode", "Выберите внешнюю или внутреннюю фильтрацию.")
    speeds = numbers(data.get("speeds"), "speeds", 0.01, 200)
    tips = sorted(set(numbers(data.get("tips"), "tips", 0.1, 50)))
    patm = number(data.get("patm"), "patm", 50000, 120000)
    pg = number(data.get("pg"), "pg", -50000, 50000)
    dp = number(data.get("dp"), "dp", 0, 50000)
    tg = number(data.get("tg"), "tg", -100, 1000)
    tm = number(data.get("tm"), "tm", -100, 200)
    limit = number(data.get("limit", 20), "limit", 0.1, 100)
    if patm + pg <= 0:
        raise ValidationError("pg", "Абсолютное давление газа должно быть положительным.")
    if patm - dp <= 0:
        raise ValidationError("dp", "Разрежение должно быть меньше атмосферного давления.")
    shape = data.get("shape", "round")
    length = number(data.get("length"), "length", 0.001, 1000)
    if shape == "round":
        diameter = number(data.get("diameter"), "diameter", 0.001, 20)
        de, area = diameter, math.pi * diameter ** 2 / 4
        geometry_input = {"diameter": diameter}
    elif shape == "rectangular":
        a = number(data.get("a"), "a", 0.001, 20)
        b = number(data.get("b"), "b", 0.001, 20)
        de, area = 2 * a * b / (a + b), a * b
        geometry_input = {"a": a, "b": b}
    else:
        raise ValidationError("shape", "Выберите круглое или прямоугольное сечение.")
    average = mean(speeds)
    correction = (patm + pg) / (patm - dp) * (tm + 273.15) / (tg + 273.15)
    # 60000 l/min per m3/s * pi/4 * 1e-6 m2 per mm2.
    factor = 0.015 * math.pi * average * correction
    candidates = [{"diameter": tip, "flow": factor * tip ** 2,
                   "suitable": factor * tip ** 2 <= limit + 1e-10} for tip in tips]
    feasible = [c for c in candidates if c["suitable"]]
    selected = max(feasible, key=lambda x: x["diameter"]) if feasible else None
    if mode == "internal":
        manual = number(data.get("selected_tip"), "selected_tip", 0.1, 50)
        if manual not in tips:
            raise ValidationError("selected_tip", "Выбранного наконечника нет в списке доступных.")
        selected = next(c for c in candidates if c["diameter"] == manual)
    warnings = []
    if selected is None:
        warnings.append("Нет наконечника с расходом в пределах заданного ограничения насоса.")
    elif not selected["suitable"]:
        warnings.append("Расход выбранного наконечника превышает ограничение насоса.")
    if length / de < 5.5:
        warnings.append("Короткий прямой участок: схему точек должен проверить специалист по методике.")
    if min(speeds) < 4:
        warnings.append("Есть скорость ниже 4 м/с — вне области применения ГОСТ 17.2.4.06-90.")
    normalized = {"title": title.strip(), "mode": mode, "shape": shape,
                  "length": length, **geometry_input, "speeds": speeds,
                  "tips": tips, "patm": patm, "pg": pg, "dp": dp,
                  "tg": tg, "tm": tm, "limit": limit}
    if mode == "internal":
        normalized["selected_tip"] = manual
    return {"input": normalized, "method": METHOD, "average_speed": average,
            "standard_deviation": stdev(speeds) if len(speeds) > 1 else 0,
            "equivalent_diameter": de, "area": area, "length_ratio": length / de,
            "gas_flow_m3_h": area * average * 3600,
            "correction": correction, "ideal_max_diameter": math.sqrt(limit / factor),
            "candidates": candidates, "selected": selected, "warnings": warnings,
            "scope": "Сухой газ, идеальная газовая модель, ручной ввод. Профильная верификация методики не выполнена."}
