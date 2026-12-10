package com.calculation.tipcalculation

import android.content.Context
import androidx.room.Room
import androidx.test.platform.app.InstrumentationRegistry
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import com.calculation.tipcalculation.data.local.AppDatabase
import com.calculation.tipcalculation.data.local.entity.SpeedCountEntity
import com.calculation.tipcalculation.data.local.entity.ExternalFilterTipEntity
import com.calculation.tipcalculation.presentation.core.MainActivity
import kotlinx.coroutines.runBlocking
import org.junit.Rule
import org.junit.Test
import org.junit.Assert.*

class NativeWorkflowTest {
    @get:Rule val ui = createAndroidComposeRule<MainActivity>()

    @Test fun nativeLaunch() {
        ui.onNodeWithText("EmissionProbe").assertIsDisplayed()
        ui.onNodeWithText("Внешняя фильтрация").assertIsDisplayed()
    }

    @Test fun externalCalculationValidationAndSave() {
        val ctx=InstrumentationRegistry.getInstrumentation().targetContext
        val db=Room.databaseBuilder(ctx,AppDatabase::class.java,"app_database").build()
        runBlocking {
            db.speedDao().deleteAll();db.speedDao().insert(SpeedCountEntity(speedCount=3))
            db.externalFilterTipDao().getAllSync().forEach { db.externalFilterTipDao().delete(it) }
            listOf(4.0,5.0,6.0,8.0).forEach { db.externalFilterTipDao().insert(ExternalFilterTipEntity(value=it)) }
        }
        db.close()
        ui.onNodeWithText("Внешняя фильтрация").performClick()
        ui.onNodeWithText("Новый расчёт").performClick()
        ui.waitUntil(10000) { ui.onAllNodesWithTag("external-field-0").fetchSemanticsNodes().isNotEmpty() }
        fun scrollToTag(tag:String) { ui.onNodeWithTag("external-form").performScrollToNode(hasTestTag(tag)) }
        fun fill(tag:String,value:String) {
            scrollToTag(tag)
            ui.onNode(hasSetTextAction() and hasAnyAncestor(hasTestTag(tag)), useUnmergedTree=true).performTextReplacement(value)
        }
        listOf("101325","-250","120","20","1500").forEachIndexed { i,v -> fill("external-field-$i",v) }
        listOf("8","10","12").forEachIndexed { i,v -> fill("external-speed-$i",v) }
        ui.onNodeWithTag("external-form").performScrollToNode(hasText("Подтвердить"))
        ui.onNodeWithText("Подтвердить").performClick()
        ui.waitUntil(10000) { ui.onAllNodesWithText("Результат").fetchSemanticsNodes().isNotEmpty() }
        ui.onNodeWithText("Исходные данные").assertExists()
        ui.onNode(hasScrollAction()).performScrollToNode(hasText("Сохранить результат"))
        ui.onNodeWithText("Сохранить результат").performClick()
        ui.waitUntil(10000) { ui.onAllNodesWithText("Сохранённые вычисления").fetchSemanticsNodes().isNotEmpty() }
    }
}
