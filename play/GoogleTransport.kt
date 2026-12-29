// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store

import com.aurora.gplayapi.net.HttpEngine
import com.aurora.gplayapi.net.HttpResponse
import com.aurora.gplayapi.net.PlayRequest
import com.aurora.gplayapi.net.RequestBody
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.net.URI
import java.net.URLEncoder
import java.util.Locale
import java.util.zip.GZIPInputStream
import javax.net.ssl.HttpsURLConnection

/** No credentials, persistent cookies, HTTP fallbacks, custom CAs or cross-host RPC redirects. */
internal object GoogleTransport : HttpEngine {
    private val api = setOf("play.google.com", "android.clients.google.com", "play.googleapis.com")
    private val delivery = setOf("gvt1.com", "gvt2.com", "googleusercontent.com", "play.googleapis.com", "gstatic.com")
    internal fun allowed(uri: URI, download: Boolean): Boolean {
        val host = uri.host?.lowercase(Locale.ROOT) ?: return false
        if (uri.scheme != "https" || uri.rawUserInfo != null || uri.port !in setOf(-1, 443) ||
            uri.rawFragment != null) return false
        return if (!download) host in api else delivery.any { host == it || host.endsWith(".$it") }
    }

    private fun connect(uri: URI, download: Boolean): HttpsURLConnection {
        if (!allowed(uri, download)) throw IOException("Untrusted host")
        return (uri.toURL().openConnection() as HttpsURLConnection).apply {
            instanceFollowRedirects = false
            connectTimeout = 12_000
            readTimeout = 25_000
            useCaches = false
            setRequestProperty("Accept-Encoding", if (download) "identity" else "gzip")
        }
    }

    private fun encode(s: String) = URLEncoder.encode(s, "UTF-8")
    private fun form(m: Map<String, String>) = m.entries.joinToString("&") { encode(it.key) + "=" + encode(it.value) }

    override suspend fun execute(request: PlayRequest): HttpResponse {
        val uri = URI(request.url + (if (request.query.isEmpty()) "" else
            (if ('?' in request.url) "&" else "?") + form(request.query).replace("+", "%20")))
        val conn = connect(uri, false)
        try {
            conn.requestMethod = request.method.name
            for ((k, v) in request.headers) conn.setRequestProperty(k, v)
            val payload = when (val body = request.body) {
                is RequestBody.Bytes -> body.contentType to body.bytes
                is RequestBody.Form -> "application/x-www-form-urlencoded" to form(body.fields).toByteArray()
                null -> null
            }
            if (payload != null) {
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", payload.first)
                conn.setFixedLengthStreamingMode(payload.second.size)
                conn.outputStream.use { it.write(payload.second) }
            }
            val status = conn.responseCode
            val stream = if (status in 200..299) conn.inputStream else conn.errorStream
            val input = if (conn.contentEncoding.equals("gzip", true) && stream != null) GZIPInputStream(stream) else stream
            val data = ByteArrayOutputStream()
            input?.use {
                val b = ByteArray(16384)
                while (true) {
                    val n = it.read(b)
                    if (n < 0) break
                    if (data.size() + n > 16 * 1024 * 1024) throw IOException("Play response too large")
                    data.write(b, 0, n)
                }
            }
            val headers = mutableMapOf<String, String>()
            for ((k, v) in conn.headerFields) if (k != null && v != null) headers[k] = v.joinToString(",")
            return HttpResponse(status, data.toByteArray(), headers, conn.responseMessage ?: "")
        } finally { conn.disconnect() }
    }

    fun download(url: String, size: Long, consume: (InputStream) -> Unit) {
        var uri = URI(url)
        repeat(5) {
            val conn = connect(uri, true)
            try {
                when (conn.responseCode) {
                    301, 302, 303, 307, 308 -> uri = uri.resolve(conn.getHeaderField("Location") ?: throw IOException("Missing location"))
                    200 -> {
                        if (conn.contentLengthLong >= 0 && conn.contentLengthLong != size) throw IOException("Size mismatch")
                        conn.inputStream.use(consume)
                        return
                    }
                    else -> throw IOException("Download unavailable")
                }
            } finally { conn.disconnect() }
        }
        throw IOException("Redirect limit reached")
    }
}
