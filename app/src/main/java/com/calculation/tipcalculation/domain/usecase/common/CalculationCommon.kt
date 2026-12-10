package com.calculation.tipcalculation.domain.usecase.common

import kotlin.math.pow
import kotlin.math.sqrt

object CalculationCommon {
    const val MODEL_VERSION = "dry-ideal-gas-v1"

    fun parseInputs(values: List<String>): List<Double> = values.mapIndexed { i, text ->
        val value = text.trim().replace(',', '.').toDoubleOrNull()
        require(value != null && value.isFinite()) { "Заполните числовое поле ${i + 1}." }
        value
    }

    fun calculateAverage(speeds: List<Double>): Double {
        require(speeds.isNotEmpty() && speeds.size <= 100 && speeds.all { it.isFinite() && it > 0 && it <= 200 }) {
            "Введите от 1 до 100 скоростей в диапазоне 0–200 м/с (ноль не допускается)."
        }
        return speeds.average()
    }

    fun calculateSigma(values: List<Double>, srznach: Double): Double =
        if (values.size > 1)
            values.sumOf { (it - srznach).pow(2) } / (values.size * (values.size - 1))
        else 0.0

    fun calculateSKO(values: List<Double>): Double =
        if (values.size > 1) {
            val mean = values.average()
            val variance = values.sumOf { (it - mean).pow(2) } / (values.size - 1)
            sqrt(variance)
        } else 0.0

    fun calculateIdealTip(srznach: Double): Double =
        if (srznach > 0) 24 / sqrt(srznach) else 0.0

    fun calculateVp(
        diameter: Double,
        patmValue: Double,
        plsrValue: Double,
        tsrValue: Double,
        taspValue: Double,
        preomValue: Double,
        srznach: Double
    ): Double {
        require(listOf(diameter, patmValue, plsrValue, tsrValue, taspValue, preomValue, srznach).all { it.isFinite() }) { "Все значения должны быть конечными числами." }
        require(diameter > 0 && diameter <= 50 && srznach > 0 && srznach <= 200) { "Проверьте диаметр и скорость." }
        require(patmValue in 50000.0..120000.0 && preomValue >= 0 && patmValue - preomValue > 0 && patmValue + plsrValue > 0) { "Проверьте давления: абсолютные давления должны быть положительными." }
        require(tsrValue in -100.0..1000.0 && taspValue in -100.0..200.0) { "Температура вне допустимого диапазона." }
        // d in mm, pressure in Pa, temperature in Celsius, output in l/min.
        return 0.015 * kotlin.math.PI * diameter.pow(2) * srznach *
            (patmValue + plsrValue) / (patmValue - preomValue) *
            (273.15 + taspValue) / (273.15 + tsrValue)
    }
}
