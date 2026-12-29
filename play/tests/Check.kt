// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store

import com.aurora.gplayapi.model.*
import com.aurora.gplayapi.web.WebPlayClient
import java.io.File
import java.net.URI
import java.security.MessageDigest
import java.util.Base64
import java.util.Locale
import kotlinx.coroutines.runBlocking

fun main(args: Array<String>) {
    fun reject(block: () -> Unit) {
        check(runCatching(block).isFailure) { "Expected rejection" }
    }
    val fixture = File(args[0])
    val id = "dev.terra.testcluster"
    SplitIdentity.check(listOf(fixture), id, 91)
    reject { SplitIdentity.check(listOf(fixture), id, 92) }
    reject { SplitIdentity.check(listOf(fixture), id+"2", 91) }
    reject { SplitIdentity.check(listOf(fixture, fixture), id, 91) }
    val bytes = MessageDigest.getInstance("SHA-256").digest(fixture.readBytes())
    val hash = bytes.joinToString("") { "%02x".format(it) }
    Delivery.verify(fixture, fixture.length(), hash, bytes)
    reject { Delivery.verify(fixture, fixture.length(), "0".repeat(64), bytes) }
    check(PlayBridge.validId("org.mozilla.firefox"))
    check(!PlayBridge.validId("com.play.app&referrer=other"))
    check(GoogleTransport.allowed(URI("https://play.googleapis.com/path"), false))
    for (url in listOf("https://evilgvt1.com","https://play.googleapis.com:90/",
        "https://bad@play.googleapis.com/","http://play.googleapis.com","https://gvt1.com.test/"))
        check(!GoogleTransport.allowed(URI(url), true))
    val app = App(packageName = id, inPlayStore = true, versionCode = 91, isFree = true, offerType = 1,
        certificateSetList = listOf(CertificateSet("",Base64.getUrlEncoder().withoutPadding().encodeToString(bytes))))
    val base = AppFile(url = "https://play.googleapis.com/1", size = 8, sha256 = hash)
    val part = base.copy(type = AppFile.Type.SPLIT, url = "https://play.googleapis.com/2")
    val files = listOf(base, part)
    check(Delivery.checkPlan(app, id, files).bytes == 16L)
    reject { Delivery.checkPlan(app.copy(isFree = false), id, files) }
    reject { Delivery.checkPlan(app.copy(restriction = Restriction.UNAVAILABLE_COUNTRY), id, files) }
    reject { Delivery.checkPlan(app.copy(certificateSetList = emptyList()), id, files) }
    reject { Delivery.checkPlan(app, id, listOf(part)) }
    reject { Delivery.checkPlan(app, id, listOf(base, part.copy(type = AppFile.Type.OBB))) }
    reject { Delivery.checkPlan(app, id, listOf(base, part.copy(sha256 = ""))) }
    reject { Delivery.checkPlan(app, id, listOf(base, part.copy(url = "https://example.com/1"))) }
    println("PASS split manifests, digests, paid/region checks, package and HTTPS validation")
    if (args.contains("--live-search")) runBlocking {
        val real = WebPlayClient(GoogleTransport, Locale.US).search.results("firefox")
            .clusters.flatMap { it.apps }.filter { it.isFree }
        check(real.any { it.packageName == "org.mozilla.firefox" })
        println("PASS free apps from Play including Firefox, count ${real.size}")
    }
}
