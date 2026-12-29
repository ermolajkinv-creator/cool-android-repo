// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store

import java.io.DataInputStream
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.ZipFile

/**
 * PackageManager.getPackageArchiveInfo(file) only supports standalone APKs on some
 * Android releases. Check each split's manifest before staging. PackageInstaller is
 * still authoritative for the complete cluster, including signature verification.
 * Only reads the root start-element in Android's ResXMLTree binary resource format.
 */
internal object SplitIdentity {
    fun check(files: List<File>, expected: String, version: Long) {
        val names = mutableSetOf<String>()
        files.forEach { file ->
            val bytes = ZipFile(file).use { zip ->
                val manifest = requireNotNull(zip.getEntry("AndroidManifest.xml"))
                require(manifest.size in 8..4L*1024*1024)
                val data = ByteArray(manifest.size.toInt())
                DataInputStream(zip.getInputStream(manifest)).use {
                    it.readFully(data)
                    require(it.read() == -1)
                }
                data
            }
            val attrs = rootAttributes(bytes)
            val split = requireNotNull(attrs["split"])
            require(split.isNotBlank() && names.add(split) && attrs["package"] == expected)
            val low = requireNotNull(attrs["versionCode"]).toLong()
            val high = attrs["versionCodeMajor"]?.toLong() ?: 0L
            require(low in 0..0xffffffffL && high in 0..0x7fffffffL && (high shl 32 or low) == version)
        }
    }

    private fun rootAttributes(bytes: ByteArray): Map<String, String> {
        val data = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        fun short(offset: Int) = data.getShort(offset).toInt() and 65535
        fun byte(offset: Int) = data.get(offset).toInt() and 255
        fun int(offset: Int) = data.getInt(offset)
        require(short(0) == 3 && short(2) == 8 && int(4) == bytes.size)
        var chunk = 8
        var table = 0
        var end = 0
        fun str(index: Int): String {
            require(table > 0 && index in 0 until int(table+8) && index < (end-table)/4)
            val offset = int(table + short(table+2) + index*4)
            val start = int(table+20)
            require(offset in 0 until end-table && start in 0 until end-table)
            var cursor = table + start + offset
            if (int(table+16) and 256 != 0) {
                fun count(): Int {
                    val n = byte(cursor++)
                    return if (n < 128) n else ((n and 127) shl 8) or byte(cursor++)
                }
                count()
                val n = count()
                require(n <= 4096 && cursor+n < end)
                return String(bytes, cursor, n, Charsets.UTF_8)
            }
            val n = short(cursor)
            require(n <= 4096 && cursor+2+n*2 < end)
            return String(bytes, cursor+2, n*2, Charsets.UTF_16LE)
        }
        while (chunk < bytes.size) {
            val size = int(chunk+4)
            val header = short(chunk+2)
            require(size in 8..bytes.size-chunk && header in 8..size)
            when (short(chunk)) {
                1 -> {
                    require(table == 0 && header >= 28)
                    table = chunk
                    end = chunk+size
                }
                0x0102 -> {
                    val elem = chunk+header
                    require(str(int(elem+4)) == "manifest")
                    val start = elem + short(elem+8)
                    val stride = short(elem+10)
                    val count = short(elem+12)
                    require(stride >= 20 && count <= 128 && start+stride*count <= chunk+size)
                    val result = mutableMapOf<String,String>()
                    repeat(count) { i ->
                        val attr = start+stride*i
                        val name = str(int(attr+4))
                        if (name in setOf("package","split","versionCode","versionCodeMajor")) {
                            val value = int(attr+16)
                            val text = when(byte(attr+15)) {
                                3 -> str(value)
                                16, 17 -> (value.toLong() and 0xffffffffL).toString()
                                else -> error("Invalid split attribute")
                            }
                            require(result.put(name, text) == null)
                        }
                    }
                    return result
                }
            }
            chunk += size
        }
        error("Missing manifest element")
    }
}
