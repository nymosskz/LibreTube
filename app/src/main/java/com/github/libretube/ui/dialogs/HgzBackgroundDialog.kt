package com.github.libretube.ui.dialogs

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
