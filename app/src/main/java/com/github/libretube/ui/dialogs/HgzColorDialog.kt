package com.github.libretube.ui.dialogs

import android.app.Dialog
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.View
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.TextView
import androidx.fragment.app.DialogFragment
import com.github.libretube.R
import com.github.libretube.constants.PreferenceKeys
import com.github.libretube.helpers.PreferenceHelper
import com.github.libretube.helpers.ThemeHelper
import com.google.android.material.dialog.MaterialAlertDialogBuilder

class HgzColorDialog : DialogFragment() {
    override fun onCreateDialog(savedInstanceState: Bundle?): Dialog {
        val context = requireContext()
        val dp = resources.displayMetrics.density
        fun px(value: Int) = (value * dp).toInt()

        val start = FloatArray(3)
        Color.colorToHSV(ThemeHelper.getCustomColor(), start)
        var hue = start[0]
        var level = if (start[2] >= 0.99f) {
            ((start[1] - 0.25f) / 0.75f * 50).toInt()
        } else {
            (50 + (1 - start[2]) / 0.6f * 50).toInt()
        }.coerceIn(0, 100)

        fun colorAt(h: Float, p: Int): Int {
            val s = if (p <= 50) 0.25f + 0.75f * p / 50 else 1f
            val v = if (p <= 50) 1f else 1f - 0.6f * (p - 50) / 50
            return Color.HSVToColor(floatArrayOf(h, s, v))
        }

        fun gradient(colors: IntArray) =
            GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, colors)

        fun bar(maximum: Int, value: Int) = SeekBar(context).apply {
            max = maximum
            progress = value
            progressDrawable = ColorDrawable(Color.TRANSPARENT)
            thumb = GradientDrawable().apply {
                setColor(Color.WHITE)
                setStroke(px(1), Color.BLACK)
                setSize(px(8), px(44))
            }
            splitTrack = false
            setPadding(px(4), 0, px(4), 0)
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, px(44))
        }

        fun label(value: String) = TextView(context).apply {
            text = value
            textSize = 16f
            setPadding(0, px(16), 0, px(8))
        }

        val preview = View(context).apply {
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, px(32))
        }
        val hueBar = bar(360, hue.toInt())
        hueBar.background = gradient(IntArray(7) { Color.HSVToColor(floatArrayOf(it * 60f, 1f, 1f)) })
        val levelBar = bar(100, level)

        fun refresh() {
            levelBar.background = gradient(intArrayOf(colorAt(hue, 0), colorAt(hue, 50), colorAt(hue, 100)))
            preview.setBackgroundColor(colorAt(hue, level))
        }

        val listener = object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar, value: Int, fromUser: Boolean) {
                if (seekBar === hueBar) hue = value.toFloat() else level = value
                refresh()
            }

            override fun onStartTrackingTouch(seekBar: SeekBar) = Unit
            override fun onStopTrackingTouch(seekBar: SeekBar) = Unit
        }
        hueBar.setOnSeekBarChangeListener(listener)
        levelBar.setOnSeekBarChangeListener(listener)
        refresh()

        val content = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(px(24), px(8), px(24), 0)
            addView(preview)
            addView(label("Color"))
            addView(hueBar)
            addView(label("Intensidad"))
            addView(levelBar)
        }

        return MaterialAlertDialogBuilder(context)
            .setTitle(R.string.custom_color_title)
            .setView(content)
            .setNegativeButton(android.R.string.cancel, null)
            .setPositiveButton(android.R.string.ok) { _, _ ->
                val hex = String.format("#%06X", 0xFFFFFF and colorAt(hue, level))
                PreferenceHelper.putString("custom_color", hex)
                PreferenceHelper.putString(PreferenceKeys.ACCENT_COLOR, "custom")
                val app = requireContext()
                androidx.core.app.ActivityCompat.recreate(requireActivity())
                com.github.libretube.helpers.NavigationHelper.restartMainActivity(app)
            }
            .create()
    }
}
