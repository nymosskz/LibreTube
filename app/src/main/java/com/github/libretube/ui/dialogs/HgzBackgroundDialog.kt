package com.github.libretube.ui.dialogs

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
