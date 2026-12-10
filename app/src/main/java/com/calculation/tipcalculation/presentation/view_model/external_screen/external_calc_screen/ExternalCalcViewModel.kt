package com.calculation.tipcalculation.presentation.view_model.external_screen.external_calc_screen

import android.util.Log
import com.calculation.tipcalculation.domain.usecase.common.CalculationCommon
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.calculation.tipcalculation.domain.model.ExternalResultData
import com.calculation.tipcalculation.domain.usecase.external.external_calc.ExternalCalculationUseCase
import com.calculation.tipcalculation.domain.usecase.external.external_result.ClearExternalResultUseCase
import com.calculation.tipcalculation.domain.usecase.external.external_result.GetExternalResultUseCase
import com.calculation.tipcalculation.domain.usecase.external.external_result.SetExternalResultUseCase
import com.calculation.tipcalculation.domain.usecase.speed_count.GetSpeedUseCase
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class ExternalCalcViewModel @Inject constructor(
    private val getSpeedUseCase: GetSpeedUseCase,
    private val externalCalculationUseCase: ExternalCalculationUseCase,
    private val setExternalResultUseCase: SetExternalResultUseCase,
    private val getExternalResultUseCase: GetExternalResultUseCase,
    private val clearExternalResultUseCase: ClearExternalResultUseCase
) : ViewModel() {

    private val _speedCount = MutableStateFlow(0)
    val speedCount: StateFlow<Int> = _speedCount
    val error = MutableStateFlow<String?>(null)

    val savedResult: StateFlow<ExternalResultData?> = getExternalResultUseCase()

    init {
        loadSpeedCount()
    }

    private fun loadSpeedCount() {
        viewModelScope.launch {
            val result = getSpeedUseCase()
            _speedCount.value = result?.speedCount ?: 0
        }
    }

    fun calculateExternalResult(
        fieldValues: List<String>,
        speeds: List<String>,
        onSuccess: () -> Unit = {}
    ) {
        viewModelScope.launch {
            try {
                error.value = null
                require(fieldValues.size == 5) { "Заполните все параметры." }
                val (patm, plsr, tsr, tasp, preom) = CalculationCommon.parseInputs(fieldValues)
                val speedDoubles = CalculationCommon.parseInputs(speeds)

                val result = externalCalculationUseCase.calculateExternal(
                    speeds = speedDoubles,
                    patm = patm,
                    plsr = plsr,
                    tsr = tsr,
                    tasp = tasp,
                    preom = preom
                )

                Log.d("ExternalCalcViewModel", "Результат: $result")

                setExternalResultUseCase(result)
                onSuccess()

            } catch (e: Exception) {
                error.value = e.message ?: "Проверьте исходные данные."
                Log.e("ExternalCalcViewModel", "Ошибка при расчёте: ${e.message}", e)
            }
        }
    }

    fun clearResult() {
        clearExternalResultUseCase()
    }
}

