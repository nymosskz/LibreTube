import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube"
ayuda = java / "helpers/HgzBackground.kt"
dialogo = java / "ui/dialogs/HgzBackgroundDialog.kt"
assert not ayuda.exists(), "El fondo ya estaba aplicado"
cambios = {}

def cambiar(f, patron, nuevo):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    t2, n = re.subn(patron, lambda m: nuevo(m), t, count=1)
    assert n, f"No encontrado en {f.name}: {patron}"
    cambios[f] = t2

cambiar(java / "ui/base/BaseActivity.kt", r'    override fun attachBaseContext', lambda m: '''    override fun onPostCreate(savedInstanceState: Bundle?) {
        super.onPostCreate(savedInstanceState)
        com.github.libretube.helpers.HgzBackground.apply(this)
    }

''' + m[0])

cambiar(java / "ui/preferences/AppearanceSettings.kt", r'        val changeIcon = ', lambda m: '''        findPreference<Preference>("hgz_background")?.setOnPreferenceClickListener {
            com.github.libretube.ui.dialogs.HgzBackgroundDialog().show(childFragmentManager, "fondo")
            true
        }

''' + m[0])

cambiar(base / "res/xml/appearance_settings.xml", r'[ \t]*<Preference\s+android:icon="@drawable/ic_frame"', lambda m: '''        <Preference
            android:icon="@drawable/ic_frame"
            app:key="hgz_background"
            app:title="@string/hgz_background_title" />

''' + m[0])

cambiar(base / "res/values/strings.xml", r'</resources>', lambda m:
        '    <string name="hgz_background_title" translatable="false">Foto de fondo</string>\n' + m[0])

AYUDA = '''package com.github.libretube.helpers

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorFilter
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.drawable.Drawable
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import androidx.appcompat.app.AppCompatActivity
import androidx.core.graphics.ColorUtils
import androidx.fragment.app.DialogFragment
import androidx.fragment.app.Fragment
import androidx.fragment.app.FragmentManager
import com.github.libretube.ui.activities.MainActivity
import com.github.libretube.ui.activities.SettingsActivity
import com.github.libretube.ui.fragments.AudioPlayerFragment
import com.github.libretube.ui.fragments.PlayerFragment
import com.google.android.material.appbar.AppBarLayout
import com.google.android.material.bottomnavigation.BottomNavigationView
import java.io.File

object HgzBackground {
    fun file(context: Context) = File(context.filesDir, "hgz_fondo.jpg")

    fun opacity() = PreferenceHelper.getString("hgz_fondo_opacidad", "40").toIntOrNull() ?: 40

    fun apply(activity: AppCompatActivity) {
        if (activity !is MainActivity && activity !is SettingsActivity) return
        if (!file(activity).exists()) return
        val bitmap = BitmapFactory.decodeFile(file(activity).path) ?: return

        val color = ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)
        val overlay = ColorUtils.setAlphaComponent(color, 255 * (100 - opacity()) / 100)
        activity.window.setBackgroundDrawable(CropDrawable(bitmap, overlay))

        val root = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0) as? ViewGroup
            ?: return
        root.background = null
        for (i in 0 until root.childCount) {
            val child = root.getChildAt(i)
            if (child is AppBarLayout) {
                child.setBackgroundColor(Color.TRANSPARENT)
                child.statusBarForeground = null
            }
            if (child is BottomNavigationView) child.background?.mutate()?.alpha = 180
        }

        activity.supportFragmentManager.registerFragmentLifecycleCallbacks(
            object : FragmentManager.FragmentLifecycleCallbacks() {
                override fun onFragmentViewCreated(
                    fm: FragmentManager,
                    f: Fragment,
                    v: View,
                    savedInstanceState: Bundle?
                ) {
                    val covered = generateSequence(f) { it.parentFragment }.any {
                        it is DialogFragment || it is PlayerFragment || it is AudioPlayerFragment
                    }
                    if (!covered) v.background = null
                }
            },
            true
        )
    }

    private class CropDrawable(private val bitmap: Bitmap, overlay: Int) : Drawable() {
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
        private val shade = Paint().apply { color = overlay }
        private val matrix = Matrix()

        override fun draw(canvas: Canvas) {
            val scale = maxOf(
                bounds.width().toFloat() / bitmap.width,
                bounds.height().toFloat() / bitmap.height
            )
            matrix.setScale(scale, scale)
            matrix.postTranslate(
                (bounds.width() - bitmap.width * scale) / 2,
                (bounds.height() - bitmap.height * scale) / 2
            )
            canvas.drawBitmap(bitmap, matrix, paint)
            canvas.drawRect(bounds, shade)
        }

        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(colorFilter: ColorFilter?) = Unit

        @Deprecated("Deprecated in Java")
        override fun getOpacity() = PixelFormat.OPAQUE
    }
}
'''

DIALOGO = '''package com.github.libretube.ui.dialogs

import android.app.Dialog
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.app.ActivityCompat
import androidx.fragment.app.DialogFragment
import com.github.libretube.R
import com.github.libretube.helpers.HgzBackground
import com.github.libretube.helpers.NavigationHelper
import com.github.libretube.helpers.PreferenceHelper
import com.google.android.material.dialog.MaterialAlertDialogBuilder

class HgzBackgroundDialog : DialogFragment() {
    private var preview: ImageView? = null

    private val picker = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) save(uri)
    }

    private fun save(uri: Uri) {
        val context = context ?: return
        val bitmap = runCatching {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                val source = ImageDecoder.createSource(context.contentResolver, uri)
                ImageDecoder.decodeBitmap(source) { decoder, info, _ ->
                    decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                    val largest = maxOf(info.size.width, info.size.height)
                    decoder.setTargetSampleSize(maxOf(1, largest / 2000))
                }
            } else {
                context.contentResolver.openInputStream(uri).use {
                    BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = 2 })
                }
            }
        }.getOrNull() ?: return
        HgzBackground.file(context).outputStream().use {
            bitmap.compress(Bitmap.CompressFormat.JPEG, 90, it)
        }
        preview?.setImageBitmap(bitmap)
    }

    private fun restart() {
        val app = requireContext()
        ActivityCompat.recreate(requireActivity())
        NavigationHelper.restartMainActivity(app)
    }

    override fun onCreateDialog(savedInstanceState: Bundle?): Dialog {
        val context = requireContext()
        val dp = resources.displayMetrics.density
        fun px(value: Int) = (value * dp).toInt()

        val image = ImageView(context).apply {
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, px(220))
            scaleType = ImageView.ScaleType.CENTER_CROP
            setImageBitmap(BitmapFactory.decodeFile(HgzBackground.file(context).path))
            imageAlpha = 255 * HgzBackground.opacity() / 100
        }
        preview = image

        val label = TextView(context).apply {
            text = "Opacidad de la foto: ${HgzBackground.opacity()}%"
            setPadding(0, px(16), 0, px(8))
        }
        var value = HgzBackground.opacity()
        val bar = SeekBar(context).apply {
            max = 100
            progress = value
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar, progress: Int, fromUser: Boolean) {
                    value = progress
                    label.text = "Opacidad de la foto: $progress%"
                    image.imageAlpha = 255 * progress / 100
                }

                override fun onStartTrackingTouch(seekBar: SeekBar) = Unit
                override fun onStopTrackingTouch(seekBar: SeekBar) = Unit
            })
        }
        val choose = Button(context).apply {
            text = "Elegir foto"
            setOnClickListener { picker.launch("image/*") }
        }

        val content = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(px(24), px(8), px(24), 0)
            addView(image)
            addView(choose)
            addView(label)
            addView(bar)
        }

        return MaterialAlertDialogBuilder(context)
            .setTitle(R.string.hgz_background_title)
            .setView(content)
            .setNegativeButton(android.R.string.cancel, null)
            .setNeutralButton("Quitar foto") { _, _ ->
                HgzBackground.file(context).delete()
                restart()
            }
            .setPositiveButton(android.R.string.ok) { _, _ ->
                PreferenceHelper.putString("hgz_fondo_opacidad", value.toString())
                restart()
            }
            .create()
    }
}
'''
for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
ayuda.write_text(AYUDA, encoding="utf-8")
dialogo.write_text(DIALOGO, encoding="utf-8")
print("LISTO")
