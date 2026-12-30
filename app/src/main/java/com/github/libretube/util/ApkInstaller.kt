package com.github.libretube.util

import android.content.Intent
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.FileProvider
import androidx.lifecycle.lifecycleScope
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import com.google.android.material.progressindicator.LinearProgressIndicator
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

object ApkInstaller {
    fun downloadAndInstall(activity: AppCompatActivity, releaseUrl: String) {
        val apkUrl = releaseUrl.replace("/releases/tag/", "/releases/download/") + "/hgztube.apk"
        val padding = (24 * activity.resources.displayMetrics.density).toInt()
        val bar = LinearProgressIndicator(activity).apply {
            max = 100
            setPadding(padding, padding, padding, 0)
        }
        val dialog = MaterialAlertDialogBuilder(activity)
            .setTitle("Descargando actualización")
            .setView(bar)
            .setCancelable(false)
            .setNegativeButton(android.R.string.cancel, null)
            .show()

        val job = activity.lifecycleScope.launch {
            try {
                val file = withContext(Dispatchers.IO) {
                    val folder = File(activity.cacheDir, "updates").apply { mkdirs() }
                    val target = File(folder, "hgztube.apk")
                    val connection = URL(apkUrl).openConnection() as HttpURLConnection
                    connection.connectTimeout = 15000
                    connection.readTimeout = 30000
                    try {
                        check(connection.responseCode == 200)
                        val total = connection.contentLength
                        var done = 0
                        var shown = -1
                        connection.inputStream.use { input ->
                            target.outputStream().use { output ->
                                val buffer = ByteArray(64 * 1024)
                                while (true) {
                                    ensureActive()
                                    val read = input.read(buffer)
                                    if (read < 0) break
                                    output.write(buffer, 0, read)
                                    done += read
                                    val percent = if (total > 0) (done * 100L / total).toInt() else 0
                                    if (percent != shown) {
                                        shown = percent
                                        bar.post { bar.progress = percent }
                                    }
                                }
                            }
                        }
                        check(total <= 0 || done == total)
                    } finally {
                        connection.disconnect()
                    }
                    target
                }
                val uri = FileProvider.getUriForFile(activity, activity.packageName + ".fileprovider", file)
                activity.startActivity(
                    Intent(Intent.ACTION_VIEW)
                        .setDataAndType(uri, "application/vnd.android.package-archive")
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                )
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                e.printStackTrace()
                Toast.makeText(activity, "No se pudo actualizar", Toast.LENGTH_LONG).show()
            } finally {
                dialog.dismiss()
            }
        }
        dialog.getButton(android.content.DialogInterface.BUTTON_NEGATIVE).setOnClickListener {
            job.cancel()
            dialog.dismiss()
        }
    }
}
