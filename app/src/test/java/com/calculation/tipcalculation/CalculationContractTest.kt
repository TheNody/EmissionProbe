package com.calculation.tipcalculation

import com.calculation.tipcalculation.domain.usecase.common.CalculationCommon as C
import com.calculation.tipcalculation.domain.usecase.measurement_check.round.CalculateRoundSectionUseCase
import org.junit.Assert.*
import org.junit.Test

class CalculationContractTest {
    @Test fun independentVolumeReference() = assertEquals(7.5398223686155035, C.calculateVp(4.0,101325.0,0.0,20.0,20.0,0.0,10.0),1e-10)
    @Test fun demonstrationFlow() = assertEquals(12.808, C.calculateVp(6.0,101325.0,-250.0,120.0,20.0,1500.0,10.0),0.01)
    @Test fun largerTipExceedsPump() = assertTrue(C.calculateVp(8.0,101325.0,-250.0,120.0,20.0,1500.0,10.0)>20)
    @Test fun averageSpeed() = assertEquals(10.0,C.calculateAverage(listOf(8.0,10.0,12.0)),0.0)
    @Test fun sampleDeviation() = assertEquals(2.0,C.calculateSKO(listOf(8.0,10.0,12.0)),1e-10)
    @Test fun oneValueDeviation() = assertEquals(0.0,C.calculateSKO(listOf(10.0)),0.0)
    @Test(expected=IllegalArgumentException::class) fun emptySpeedRejected() { C.calculateAverage(emptyList()) }
    @Test(expected=IllegalArgumentException::class) fun nanSpeedRejected() { C.calculateAverage(listOf(Double.NaN)) }
    @Test(expected=IllegalArgumentException::class) fun zeroSpeedRejected() { C.calculateAverage(listOf(0.0)) }
    @Test(expected=IllegalArgumentException::class) fun missingFieldRejected() { C.parseInputs(listOf("101325","")) }
    @Test fun decimalCommaAccepted() = assertEquals(1.5,C.parseInputs(listOf("1,5")).single(),0.0)
    @Test(expected=IllegalArgumentException::class) fun nonpositivePressureRejected() { C.calculateVp(4.0,101325.0,0.0,20.0,20.0,101325.0,10.0) }
    @Test(expected=IllegalArgumentException::class) fun invalidTemperatureRejected() { C.calculateVp(4.0,101325.0,0.0,-273.15,20.0,0.0,10.0) }
    @Test fun circleEquivalentDiameter() { val r=CalculateRoundSectionUseCase()(800.0,6000.0)!!;assertEquals(800.0,r.de,0.0);assertEquals(7.5,r.lOverDe,0.0) }
    @Test fun invalidCircleRejected() = assertNull(CalculateRoundSectionUseCase()(0.0,6000.0))
}
