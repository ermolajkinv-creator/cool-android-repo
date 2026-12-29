// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.content.pm.PackageManager
import android.os.Build
import android.widget.Toast
import com.aurora.gplayapi.PlayClient
import com.aurora.gplayapi.android.NativeDeviceProperties
import com.aurora.gplayapi.device.DeviceRegistry
import com.aurora.gplayapi.model.App
import com.aurora.gplayapi.model.AppFile
import com.aurora.gplayapi.model.Restriction
import com.aurora.gplayapi.session.DefaultPlaySessions
import java.io.File
import java.io.IOException
import java.net.URI
import java.security.MessageDigest
import java.util.Base64
import java.util.Locale
import java.util.UUID

internal class Unavailable(val explanation: String) : IOException()
internal data class Plan(val app: App, val files: List<AppFile>, val bytes: Long)

internal object Delivery {
    private const val LIMIT = 2L * 1024 * 1024 * 1024
    private val digest = Regex("[0-9a-fA-F]{64}")
    private val fingerprint = Regex("[0-9a-zA-Z_-]{43}=?")
    @Volatile private var client: PlayClient? = null

    /** This object is created only after the user accepts the device-information dialog.
     * The SDK maintains an anonymous session in memory. There is no account or credential input. */
    @Synchronized private fun client(context: Context): PlayClient {
        client?.let { return it }
        val real = DeviceRegistry.parse("native", NativeDeviceProperties.read(context.applicationContext))
        val sessions = DefaultPlaySessions(GoogleTransport, real, Locale.getDefault())
        return PlayClient(GoogleTransport, sessions).also { client = it }
    }

    private fun supported(app: App, id: String) {
        if (app.packageName != id || !app.inPlayStore || app.versionCode <= 0 ||
            app.restriction != Restriction.AVAILABLE || app.offerType <= 0)
            throw Unavailable("В Google Play нет подходящей версии для этого устройства или региона.")
        if (!app.isFree) throw Unavailable("Эта версия требует покупки. Открой её в Google Play.")
        if (app.assetPacks.isNotEmpty() || app.dependencies.dependentPackages.isNotEmpty())
            throw Unavailable("Для установки нужны дополнительные пакеты Google Play.")
        if (app.certificateSetList.none { fingerprint.matches(it.sha256) })
            throw Unavailable("Google Play не прислал отпечаток подписи. Без него загрузка недоступна.")
    }

    suspend fun plan(context: Context, id: String): Plan {
        val api = client(context)
        val app = api.apps.details(id)
        supported(app, id)
        val files = api.delivery.resolve(id, app.versionCode, app.offerType)
        return checkPlan(app, id, files)
    }

    internal fun checkPlan(app: App, id: String, files: List<AppFile>): Plan {
        supported(app, id)
        if (files.size !in 1..96 || files.count { it.type == AppFile.Type.BASE } != 1 ||
            files.any { it.type != AppFile.Type.BASE && it.type != AppFile.Type.SPLIT } ||
            files.any { it.patch != null || it.size !in 1..LIMIT || !digest.matches(it.sha256) ||
                !GoogleTransport.allowed(URI(it.url), true) } ||
            files.map { it.url }.distinct().size != files.size)
            throw Unavailable("Для этого набора файлов нужна установка через Google Play или Aurora Store.")
        val bytes = files.sumOf { it.size }
        if (bytes > LIMIT) throw Unavailable("Размер больше 2 ГБ. Используй Google Play или Aurora Store.")
        return Plan(app, files.sortedBy { it.type != AppFile.Type.BASE }, bytes)
    }

    internal fun verify(file: File, expectedSize: Long, expectedHash: String, actual: ByteArray) {
        val hex = actual.joinToString("") { "%02x".format(it) }
        if (file.length() != expectedSize || !hex.equals(expectedHash, true))
            throw Unavailable("Контрольная сумма APK не совпала. Установка отменена.")
    }

    fun install(context: Context, plan: Plan, progress: (String, Int) -> Unit, alive: () -> Unit) {
        val dir = File(context.cacheDir, "play-" + UUID.randomUUID())
        if (!dir.mkdir()) throw IOException("Staging directory")
        try {
            if (dir.usableSpace < 2 * plan.bytes + 32 * 1024 * 1024)
                throw Unavailable("Недостаточно места для загрузки и проверки приложений.")
            var done = 0L
            var percent = -1
            val files = plan.files.mapIndexed { i, part ->
                alive()
                val dest = File(dir, if (i == 0) "base.apk" else "split_$i.apk")
                val sha256 = MessageDigest.getInstance("SHA-256")
                GoogleTransport.download(part.url, part.size) { source ->
                    dest.outputStream().use { out ->
                        val buf = ByteArray(65536)
                        var copied = 0L
                        while (true) {
                            alive()
                            val n = source.read(buf)
                            if (n < 0) break
                            copied += n
                            if (copied > part.size) throw IOException("Oversized response")
                            sha256.update(buf, 0, n)
                            out.write(buf, 0, n)
                            done += n
                            val pct = (100 * done / plan.bytes).toInt()
                            if (pct != percent) {
                                percent = pct
                                progress("Загрузка · файл ${i+1} из ${plan.files.size} · $pct%", pct)
                            }
                        }
                    }
                }
                verify(dest, part.size, part.sha256, sha256.digest())
                dest
            }
            alive()
            progress("Проверяем подпись и версию…", 100)
            verifyCluster(context, plan.app, files)
            alive()
            progress("Готовим установку…", 100)
            stage(context, plan, files, alive)
        } finally { dir.deleteRecursively() }
    }

    @Suppress("DEPRECATION")
    private fun verifyCluster(ctx: Context, app: App, files: List<File>) {
        val path = files.first().absolutePath
        // Android 9 and 10 only collect archive signers if the legacy flag is also set.
        val flags = PackageManager.GET_SIGNATURES or
            (if (Build.VERSION.SDK_INT >= 28) PackageManager.GET_SIGNING_CERTIFICATES else 0)
        val pkg = ctx.packageManager.getPackageArchiveInfo(path, flags)
            ?: throw Unavailable("Android не смог проверить набор APK. Открой приложение в магазине.")
        val version = if (Build.VERSION.SDK_INT >= 28) pkg.longVersionCode else pkg.versionCode.toLong()
        if (pkg.packageName != app.packageName || version != app.versionCode)
            throw Unavailable("Имя пакета, версия или набор файлов не совпадают.")
        try {
            SplitIdentity.check(files.drop(1), app.packageName, version)
        } catch (_: Exception) {
            throw Unavailable("Не совпадают данные дополнительных файлов APK.")
        }
        val signers = if (Build.VERSION.SDK_INT >= 28)
            pkg.signingInfo?.apkContentsSigners ?: pkg.signatures else pkg.signatures
        val trusted = app.certificateSetList.map { it.sha256.trimEnd('=') }.toSet()
        if (signers.isNullOrEmpty() || signers.any {
                val hash = MessageDigest.getInstance("SHA-256").digest(it.toByteArray())
                Base64.getUrlEncoder().withoutPadding().encodeToString(hash) !in trusted
            }) throw Unavailable("Подпись APK не совпадает с данными Google Play. Установка отменена.")
    }

    private fun stage(ctx: Context, plan: Plan, files: List<File>, alive: () -> Unit) {
        val api = ctx.packageManager.packageInstaller
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply {
            setAppPackageName(plan.app.packageName)
            setSize(plan.bytes)
            if (Build.VERSION.SDK_INT >= 31) setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_REQUIRED)
            if (Build.VERSION.SDK_INT >= 33) setPackageSource(PackageInstaller.PACKAGE_SOURCE_STORE)
        }
        val id = api.createSession(params)
        try {
            api.openSession(id).use { session ->
                for (file in files) {
                    alive()
                    session.openWrite(file.name, 0L, file.length()).use { dest ->
                        file.inputStream().use { it.copyTo(dest, 65536) }
                        session.fsync(dest)
                    }
                }
                val status = Intent(ctx, PlayStatus::class.java).setAction("dev.terra.store.PLAY_INSTALL.$id")
                // PackageInstaller supplies status and the system confirmation intent as extras.
                val flags = PendingIntent.FLAG_UPDATE_CURRENT or
                    (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0)
                val callback = PendingIntent.getBroadcast(ctx, id, status, flags)
                alive()
                session.commit(callback.intentSender)
            }
        } catch (e: Exception) {
            runCatching { api.abandonSession(id) }
            throw e
        }
    }
}

/** Non-exported. Only the explicit install session callback delivers results here. */
class PlayStatus : BroadcastReceiver() {
    @Suppress("DEPRECATION")
    override fun onReceive(context: Context, intent: Intent) {
        val id = intent.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1)
        if (id < 0 || intent.action != "dev.terra.store.PLAY_INSTALL.$id") return
        val text = when (intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                val confirm = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT) ?: return
                try {
                    context.startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    return
                } catch (_: RuntimeException) {
                    runCatching { context.packageManager.packageInstaller.abandonSession(id) }
                    "Android не открыл окно установки."
                }
            }
            PackageInstaller.STATUS_SUCCESS -> "Приложение установлено"
            PackageInstaller.STATUS_FAILURE_ABORTED -> "Установка отменена"
            PackageInstaller.STATUS_FAILURE_STORAGE -> "На устройстве недостаточно места"
            PackageInstaller.STATUS_FAILURE_CONFLICT -> "Проверь подпись и версию установленного приложения"
            PackageInstaller.STATUS_FAILURE_INCOMPATIBLE -> "Приложение несовместимо с устройством"
            else -> "Android не смог установить приложение"
        }
        Toast.makeText(context, text, Toast.LENGTH_LONG).show()
    }
}
