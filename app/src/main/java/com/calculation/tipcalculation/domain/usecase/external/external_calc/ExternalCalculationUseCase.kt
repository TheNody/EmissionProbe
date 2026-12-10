package com.calculation.tipcalculation.domain.usecase.external.external_calc

import com.calculation.tipcalculation.domain.model.ExternalResultData
import com.calculation.tipcalculation.domain.repository.ExternalFilterTipRepository
import com.calculation.tipcalculation.domain.usecase.common.CalculationCommon
import javax.inject.Inject
import kotlin.math.abs
import kotlin.math.sqrt

class ExternalCalculationUseCase @Inject constructor(
    private val filterRepository: ExternalFilterTipRepository
) {
    suspend fun calculateExternal(speeds: List<Double>, patm: Double, plsr: Double,
        tsr: Double, tasp: Double, preom: Double): ExternalResultData {
        val mean = CalculationCommon.calculateAverage(speeds)
        val tips = filterRepository.getAllSync().map { it.value }.distinct().sorted()
        require(tips.isNotEmpty()) { "Добавьте хотя бы один наконечник." }
        val unitFlow = CalculationCommon.calculateVp(1.0, patm, plsr, tsr, tasp, preom, mean)
        val ideal = sqrt(20.0 / unitFlow)
        val checked = tips.map { it to CalculationCommon.calculateVp(it, patm, plsr, tsr, tasp, preom, mean) }
        val suitable = checked.filter { it.second <= 20.0 + 1e-10 }.map { it.first }
        val selected = suitable.maxOrNull() ?: 0.0
        val flow = checked.firstOrNull { it.first == selected }?.second ?: 0.0
        // Historical fields remain to preserve the Room v6 snapshot schema.
        return ExternalResultData(
            patm=patm, tsr=tsr, tasp=tasp, plsr=plsr, preom=preom, speeds=speeds,
            srznach=mean, sigma=CalculationCommon.calculateSigma(speeds, mean),
            sko=CalculationCommon.calculateSKO(speeds), average=ideal,
            calculatedTip=ideal, tipSize=selected, aspUsl=flow, result=0.0,
            aspUsl1=flow, duslov1=ideal, vibrNak=selected, dreal=selected, vsp2=flow,
            closestDiameter=tips.minBy { abs(it-ideal) }, firstSuitableDiameter=selected,
            suitableDiameters=suitable, unsuitableDiameters=checked.filter { it.second>20.0 }.map { it.first },
            checkedDiametersList=checked, selectedVp=flow
        )
    }
}
