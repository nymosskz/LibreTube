AYUDA = r'''package com.github.libretube.helpers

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
import com.github.libretube.ui.activities.AboutActivity
import com.github.libretube.ui.activities.HelpActivity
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

    private fun number(key: String, default: Int) =
        PreferenceHelper.getString(key, default.toString()).toIntOrNull() ?: default

    fun zoom() = number("hgz_fondo_zoom", 100)
    fun posX() = number("hgz_fondo_x", 50)
    fun posY() = number("hgz_fondo_y", 50)

    private fun clearBars(view: View) {
        if (view is AppBarLayout) {
            view.setBackgroundColor(Color.TRANSPARENT)
            view.statusBarForeground = null
        }
        if (view is ViewGroup) {
            for (i in 0 until view.childCount) clearBars(view.getChildAt(i))
        }
    }

    fun apply(activity: AppCompatActivity) {
        val allowed = activity is MainActivity || activity is SettingsActivity ||
            activity is AboutActivity || activity is HelpActivity
        if (!allowed) return
        if (!file(activity).exists()) return
        val bitmap = BitmapFactory.decodeFile(file(activity).path) ?: return

        val color = ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)
        val overlay = ColorUtils.setAlphaComponent(color, 255 * (100 - opacity()) / 100)
        activity.window.setBackgroundDrawable(CropDrawable(bitmap, overlay, zoom(), posX(), posY()))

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
                    if (!covered) {
                        v.background = null
                        clearBars(v)
                    }
                }
            },
            true
        )
    }

    class CropDrawable(
        private val bitmap: Bitmap,
        overlay: Int,
        var zoom: Int,
        var posX: Int,
        var posY: Int
    ) : Drawable() {
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
        private val shade = Paint().apply { color = overlay }
        private val matrix = Matrix()

        override fun draw(canvas: Canvas) {
            val scale = maxOf(
                bounds.width().toFloat() / bitmap.width,
                bounds.height().toFloat() / bitmap.height
            ) * zoom / 100f
            matrix.setScale(scale, scale)
            matrix.postTranslate(
                (bounds.width() - bitmap.width * scale) * posX / 100f,
                (bounds.height() - bitmap.height * scale) * posY / 100f
            )
            canvas.save()
            canvas.clipRect(bounds)
            canvas.drawBitmap(bitmap, matrix, paint)
            canvas.drawRect(bounds, shade)
            canvas.restore()
        }

        fun setShade(color: Int) {
            shade.color = color
            invalidateSelf()
        }

        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(colorFilter: ColorFilter?) = Unit

        @Deprecated("Deprecated in Java")
        override fun getOpacity() = PixelFormat.OPAQUE
    }
}
'''

DIALOGO = r'''package com.github.libretube.ui.dialogs

import android.app.Dialog
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.view.Gravity
import android.view.View
import android.widget.ScrollView
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.app.ActivityCompat
import androidx.fragment.app.DialogFragment
import androidx.core.graphics.ColorUtils
import com.github.libretube.R
import com.github.libretube.helpers.ThemeHelper
import com.github.libretube.helpers.HgzBackground
import com.github.libretube.helpers.NavigationHelper
import com.github.libretube.helpers.PreferenceHelper
import com.google.android.material.dialog.MaterialAlertDialogBuilder

class HgzBackgroundDialog : DialogFragment() {
    private var preview: View? = null
    private var crop: HgzBackground.CropDrawable? = null
    private var opacity = HgzBackground.opacity()
    private var zoom = HgzBackground.zoom()
    private var posX = HgzBackground.posX()
    private var posY = HgzBackground.posY()

    private fun showPreview(bitmap: Bitmap) {
        val color = ThemeHelper.getThemeColor(requireContext(), android.R.attr.colorBackground)
        val shade = ColorUtils.setAlphaComponent(color, 255 * (100 - opacity) / 100)
        crop = HgzBackground.CropDrawable(bitmap, shade, zoom, posX, posY)
        preview?.background = crop
    }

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
        showPreview(bitmap)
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

        val screen = resources.displayMetrics
        val image = View(context).apply {
            layoutParams = LinearLayout.LayoutParams(
                px(260) * screen.widthPixels / screen.heightPixels,
                px(260)
            ).apply { gravity = Gravity.CENTER_HORIZONTAL }
        }
        preview = image
        BitmapFactory.decodeFile(HgzBackground.file(context).path)?.let { showPreview(it) }

        val sliders = LinearLayout(context).apply { orientation = LinearLayout.VERTICAL }

        fun slider(name: String, low: Int, high: Int, start: Int, change: (Int) -> Unit) {
            sliders.addView(TextView(context).apply {
                text = name
                setPadding(0, px(12), 0, px(4))
            })
            sliders.addView(SeekBar(context).apply {
                max = high - low
                progress = start - low
                setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                    override fun onProgressChanged(seekBar: SeekBar, progress: Int, fromUser: Boolean) {
                        change(progress + low)
                        crop?.let {
                            val color = ThemeHelper.getThemeColor(context, android.R.attr.colorBackground)
                            it.zoom = zoom
                            it.posX = posX
                            it.posY = posY
                            it.setShade(ColorUtils.setAlphaComponent(color, 255 * (100 - opacity) / 100))
                        }
                    }

                    override fun onStartTrackingTouch(seekBar: SeekBar) = Unit
                    override fun onStopTrackingTouch(seekBar: SeekBar) = Unit
                })
            })
        }
        slider("Opacidad de la foto", 0, 100, opacity) { opacity = it }
        slider("Zoom", 100, 250, zoom) { zoom = it }
        slider("Mover a los lados", 0, 100, posX) { posX = it }
        slider("Mover arriba y abajo", 0, 100, posY) { posY = it }

        val choose = Button(context).apply {
            text = "Elegir foto"
            setOnClickListener { picker.launch("image/*") }
        }

        val content = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(px(24), px(8), px(24), 0)
            addView(image)
            addView(choose)
            addView(sliders)
        }

        return MaterialAlertDialogBuilder(context)
            .setTitle(R.string.hgz_background_title)
            .setView(ScrollView(context).apply { addView(content) })
            .setNegativeButton(android.R.string.cancel, null)
            .setNeutralButton("Quitar foto") { _, _ ->
                HgzBackground.file(context).delete()
                restart()
            }
            .setPositiveButton(android.R.string.ok) { _, _ ->
                PreferenceHelper.putString("hgz_fondo_opacidad", opacity.toString())
                PreferenceHelper.putString("hgz_fondo_zoom", zoom.toString())
                PreferenceHelper.putString("hgz_fondo_x", posX.toString())
                PreferenceHelper.putString("hgz_fondo_y", posY.toString())
                restart()
            }
            .create()
    }
}
'''

import pathlib
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube"
ayuda = java / "helpers/HgzBackground.kt"
assert ayuda.exists(), "Primero hay que aplicar fondo.py"

def cambiar(f, viejo, nuevo):
    t = f.read_text(encoding="utf-8")
    assert viejo in t or nuevo in t, f"No encontrado en {f.name}: {viejo}"
    f.write_text(t.replace(viejo, nuevo), encoding="utf-8")

ayuda.write_text(AYUDA, encoding="utf-8")
(java / "ui/dialogs/HgzBackgroundDialog.kt").write_text(DIALOGO, encoding="utf-8")

# Aplicar el fondo desde la primera vez
cambiar(java / "ui/base/BaseActivity.kt",
        """override fun onPostCreate(savedInstanceState: Bundle?) {
        super.onPostCreate(savedInstanceState)""",
        """override fun onContentChanged() {
        super.onContentChanged()""")

# Tu logo en Acerca de y Ayuda
cabecera = base / "res/layout/app_icon_header.xml"
cambiar(cabecera, "@drawable/ic_launcher_lockscreen", "@mipmap/ic_launcher")
cambiar(cabecera, '        app:tint="?attr/colorSecondary"\n', "")
print("LISTO")
