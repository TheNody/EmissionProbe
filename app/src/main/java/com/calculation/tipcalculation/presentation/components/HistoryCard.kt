package com.calculation.tipcalculation.presentation.components

import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.calculation.tipcalculation.domain.model.ExternalResultHistory
import com.calculation.tipcalculation.domain.model.InternalResultHistory
import com.calculation.tipcalculation.presentation.theme.Typography

@Composable
fun InternalHistoryCard(item: InternalResultHistory) {
    Text("Исходные данные", style = Typography.headlineSmall)
    Spacer(modifier = Modifier.height(8.dp))

    ResultText("P атм", "%.2f Па".format(item.patm))
    ResultText("t среды", "%.2f °C".format(item.tsr))
    ResultText("t асп.", "%.2f °C".format(item.tasp))
    ResultText("P ср.", "%.2f Па".format(item.plsr))
    ResultText("P реом.", "%.2f Па".format(item.preom))
    ResultText("Скорости", item.speeds.joinToString("; ") { "%.2f".format(it) })
    ResultText("Выбранный диаметр", "%.4f".format(item.selectedTip))

    Spacer(modifier = Modifier.height(16.dp))
    Text("Результат", style = Typography.headlineSmall)
    Spacer(modifier = Modifier.height(8.dp))

    ResultText("Средняя скорость", "%.4f м/с".format(item.averageSpeed))
    ResultText("Идеальный наконечник", "%.4f".format(item.averageTip))
    ResultText("Расход выбранного, л/мин", "%.4f м/с".format(item.vp))
}

@Composable
fun ExternalHistoryCard(item: ExternalResultHistory) {
    Text("Исходные данные", style = Typography.headlineSmall)
    Spacer(modifier = Modifier.height(8.dp))

    ResultText("P атм", "%.2f Па".format(item.patm))
    ResultText("P ср.", "%.2f Па".format(item.plsr))
    ResultText("P реом.", "%.2f Па".format(item.preom))
    ResultText("t среды", "%.2f °C".format(item.tsr))
    ResultText("t асп.", "%.2f °C".format(item.tasp))
    ResultText("Скорости", item.speeds.joinToString("; ") { "%.2f".format(it) })

    Spacer(modifier = Modifier.height(16.dp))
    Text("Результат", style = Typography.headlineSmall)
    Spacer(modifier = Modifier.height(8.dp))

    ResultText("Средняя скорость", "%.2f м/с".format(item.srznach))
    ResultText("СКО", "%.3f".format(item.sko))
    ResultText("Дисперсия среднего", "%.2f".format(item.sigma))
    ResultText("Максимальный d при 20 л/мин", "%.2f".format(item.average))
    ResultText("Расход выбранного, л/мин", "%.2f".format(item.selectedVp))
    ResultText("Ближайший к идеальному", "%.2f".format(item.closestDiameter))
    ResultText("Подобранный наконечник, мм", "%.2f".format(item.firstSuitableDiameter))

    Spacer(modifier = Modifier.height(16.dp))
    Text("Проверенные диаметры и Vp", style = Typography.headlineSmall)

    item.checkedDiametersList.forEach { (d, vp) ->
        ResultText("Диаметр: %.2f".format(d), "Vp: %.2f".format(vp))
    }
}

