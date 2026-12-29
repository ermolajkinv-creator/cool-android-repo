// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store

import android.app.Activity
import android.app.AlertDialog
import android.content.DialogInterface
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.provider.Settings
import android.text.TextUtils
import android.text.format.Formatter
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import com.aurora.gplayapi.PlayException
import com.aurora.gplayapi.model.App
import com.aurora.gplayapi.web.WebPlayClient
import java.util.Locale
import java.util.concurrent.CancellationException
import java.util.concurrent.atomic.AtomicBoolean
import kotlinx.coroutines.runBlocking

/** All entry points are user actions from the local UI. No external URL can be supplied. */
object PlayInstall {
    private val purple = Color.rgb(98, 70, 235)
    private val ink = Color.rgb(30, 30, 44)
    private val secondary = Color.rgb(96, 93, 117)
    private const val LIGHT = android.R.style.Theme_Material_Light_Dialog_Alert

    private fun Activity.dp(value: Int) = (value * resources.displayMetrics.density + 0.5f).toInt()
    private fun Activity.usable() = !isFinishing && !isDestroyed
    private fun Activity.builder() = AlertDialog.Builder(this, LIGHT)
    private fun AlertDialog.Builder.present(): AlertDialog {
        val dialog = show()
        for (i in listOf(DialogInterface.BUTTON_POSITIVE, DialogInterface.BUTTON_NEGATIVE,
            DialogInterface.BUTTON_NEUTRAL)) dialog.getButton(i)?.apply {
            isAllCaps = false
            setTextColor(purple)
        }
        return dialog
    }

    private fun problem(e: Throwable): String = when (e) {
        is Unavailable -> e.explanation
        is PlayException.RequiresAccount, is PlayException.AppNotPurchased ->
            "Этому приложению нужен аккаунт или покупка."
        is PlayException.Unauthorized -> "Google Play не разрешил доступ без аккаунта."
        is PlayException.NotFound, is PlayException.AppRemoved, is PlayException.AppNotSupported,
        is PlayException.NoFilesAvailable -> "Нет версии для этого устройства или региона."
        is PlayException.RateLimited -> "Google Play временно ограничил запросы. Попробуй позже."
        is SecurityException -> "Проверь разрешение Terra Store на установку приложений."
        else -> "Не получилось получить данные из Google Play. Проверь интернет или открой другой магазин."
    }

    private fun fallback(a: Activity, value: String, isSearch: Boolean, text: String) {
        a.builder().setTitle("Google Play").setMessage(text)
            .setPositiveButton("Google Play") { _, _ ->
                if (isSearch) PlayBridge.search(a, value, false) else PlayBridge.open(a, value, false)
            }
            .setNeutralButton("Aurora Store") { _, _ ->
                if (isSearch) PlayBridge.search(a, value, true) else PlayBridge.open(a, value, true)
            }.setNegativeButton("Закрыть", null).present()
    }

    private class Work(private val a: Activity, label: String) {
        private val cancelled = AtomicBoolean()
        private val bar = ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal).apply {
            isIndeterminate = true
            progressTintList = ColorStateList.valueOf(purple)
            indeterminateTintList = ColorStateList.valueOf(purple)
        }
        private val dialog = a.builder().setTitle("Google Play").setMessage(label)
            .setView(LinearLayout(a).apply {
                setPadding(a.dp(24), a.dp(4), a.dp(24), a.dp(8))
                addView(bar, ViewGroup.LayoutParams.MATCH_PARENT, a.dp(8))
            })
            .setNegativeButton("Отменить") { _, _ -> cancelled.set(true) }
            .setOnCancelListener { cancelled.set(true) }
            .present().also { it.setCanceledOnTouchOutside(false) }

        fun progress(message: String, percent: Int) {
            a.runOnUiThread {
                if (!cancelled.get() && a.usable() && dialog.isShowing) {
                    dialog.setMessage(message)
                    bar.isIndeterminate = false
                    bar.progress = percent
                }
            }
        }

        fun alive() {
            if (cancelled.get() || !a.usable()) throw CancellationException()
        }

        fun <T> run(value: String, isSearch: Boolean, compute: suspend () -> T, show: (T) -> Unit) {
            Thread({
                val result: Result<T> = try {
                    alive()
                    Result.success(runBlocking { compute() })
                } catch (_: CancellationException) { return@Thread }
                  catch (e: Exception) { Result.failure(e) }
                  catch (e: LinkageError) { Result.failure(e) }
                a.runOnUiThread {
                    if (cancelled.get() || !a.usable()) return@runOnUiThread
                    dialog.dismiss()
                    result.fold(show) { fallback(a, value, isSearch, problem(it)) }
                }
            }, "Terra-Play").start()
        }
    }

    private fun clean(value: String) =
        value.replace(Regex("[\\p{Cc}\\p{Cf}]"), " ").take(120).trim()

    @JvmStatic fun search(a: Activity, query: String) {
        val text = query.trim()
        if (!a.usable() || text.isEmpty()) return
        if (text.length > 200) {
            Toast.makeText(a, "Сократи запрос до 200 символов", Toast.LENGTH_SHORT).show()
            return
        }
        Work(a, "Ищем бесплатные приложения…").run(text, true, {
            val page = WebPlayClient(GoogleTransport, Locale.getDefault()).search.results(text)
            val hits = page.clusters.flatMap { it.apps }.filter {
                it.isFree && PlayBridge.validId(it.packageName)
            }.distinctBy { it.packageName }.take(50)
            if (hits.isEmpty()) throw Unavailable("Бесплатных приложений по этому запросу не найдено.")
            hits
        }) { hits ->
            val rows = object : ArrayAdapter<App>(a, android.R.layout.simple_list_item_1, hits) {
                override fun getView(i: Int, recycled: View?, parent: ViewGroup): View {
                    val box = recycled as? LinearLayout ?: LinearLayout(a).apply {
                        orientation = LinearLayout.VERTICAL
                        setPadding(a.dp(23), a.dp(9), a.dp(23), a.dp(9))
                        for (n in 0..2) addView(TextView(a).apply {
                            setTextColor(if (n == 0) ink else secondary)
                            setSingleLine()
                            ellipsize = TextUtils.TruncateAt.END
                            textSize = when (n) { 0 -> 16f; 1 -> 14f; else -> 12f }
                            if (n == 0) typeface = Typeface.DEFAULT_BOLD
                        })
                    }
                    val item = hits[i]
                    (box.getChildAt(0) as TextView).text = clean(item.displayName).ifBlank { item.packageName }
                    (box.getChildAt(1) as TextView).text = clean(item.developerName)
                    (box.getChildAt(2) as TextView).text = item.packageName
                    return box
                }
            }
            a.builder().setTitle("Google Play · бесплатно")
                .setAdapter(rows) { _, i -> start(a, hits[i].packageName) }
                .setNeutralButton("Aurora Store") { _, _ -> PlayBridge.search(a, text, true) }
                .setNegativeButton("Закрыть", null).present()
        }
    }

    @JvmStatic fun start(a: Activity, packageId: String) {
        if (!a.usable() || !PlayBridge.validId(packageId)) return
        a.builder().setTitle("Google Play без входа")
            .setMessage("$packageId\n\nЧтобы найти совместимую версию, библиотека Aurora передаст Google модель устройства, системные характеристики, язык и код приложения. Временный сеанс останется в памяти.\n\nДоступны только бесплатные версии. Перед загрузкой ты увидишь размер и автора.")
            .setNegativeButton("Назад", null)
            .setPositiveButton("Проверить") { _, _ ->
                Work(a, "Проверяем совместимость…").run(packageId, false, {
                    Delivery.plan(a.applicationContext, packageId)
                }) { plan -> confirm(a, plan) }
            }.present()
    }

    private fun confirm(a: Activity, plan: Plan) {
        val app = plan.app
        val title = clean(app.displayName).ifBlank { app.packageName }
        val version = clean(app.versionName).ifBlank { app.versionCode.toString() }
        val size = Formatter.formatFileSize(a, plan.bytes)
        a.builder().setTitle(title).setMessage(
            "${clean(app.developerName)}\n${app.packageName}\n\nВерсия $version · $size\nФайлов APK · ${plan.files.size}\n\nTerra Store сверит подписи и контрольные суммы. Установку нужно подтвердить в Android."
        ).setNegativeButton("Отмена", null)
            .setPositiveButton("Скачать") { _, _ ->
                if (!a.packageManager.canRequestPackageInstalls()) {
                    a.builder().setTitle("Нужно разрешение Android")
                        .setMessage("Разреши установку приложений из Terra Store, вернись и повтори загрузку.")
                        .setNegativeButton("Закрыть", null)
                        .setPositiveButton("В настройки") { _, _ ->
                            try {
                                a.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    Uri.parse("package:" + a.packageName)))
                            } catch (_: RuntimeException) {
                                Toast.makeText(a, "Открой настройки установки приложений в Android", Toast.LENGTH_LONG).show()
                            }
                        }.present()
                } else {
                    val task = Work(a, "Подключаемся…")
                    task.run(app.packageName, false, {
                        Delivery.install(a.applicationContext, plan, task::progress, task::alive)
                    }) { /* Android PackageInstaller supplies the result to PlayStatus. */ }
                }
            }.present()
    }
}
