import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube"
cambios = {}

def cambiar(f, viejo, nuevo, regex=False):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    t2, n = re.subn(viejo if regex else re.escape(viejo), lambda m: nuevo, t, count=1)
    assert n, f"No encontrado en {f.name}: {viejo}"
    cambios[f] = t2

d = java / "ui/dialogs/UpdateAvailableDialog.kt"
assert "ApkInstaller" not in d.read_text(encoding="utf-8"), "Ya estaba aplicado"
cambiar(d, r"(?s)releaseUrl\?\.let \{\s*startActivity\(Intent\(Intent\.ACTION_VIEW, it\.toUri\(\)\)\)\s*\}",
        """releaseUrl?.let {
                    val activity = requireActivity() as androidx.appcompat.app.AppCompatActivity
                    com.github.libretube.util.ApkInstaller.downloadAndInstall(activity, it)
                }""", True)
for imp in ("import android.content.Intent\n", "import androidx.core.net.toUri\n"):
    cambiar(d, imp, "")

cambiar(base / "AndroidManifest.xml", "    <application",
        '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n\n    <application')
cambiar(base / "res/xml/fileprovider_paths.xml", "</paths>",
        '    <cache-path name="updates" path="updates/" />\n</paths>')

gradle = pathlib.Path("app/build.gradle.kts")
cambiar(gradle, r"versionCode = \d+", "versionCode = 74", True)
cambiar(gradle, r'versionName = "[^"]*"', 'versionName = "32.3"', True)

KOTLIN = '''package com.github.libretube.util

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
'''
for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
(java / "util/ApkInstaller.kt").write_text(KOTLIN, encoding="utf-8")
print("LISTO")
