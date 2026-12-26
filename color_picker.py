import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube"
dialogo = java / "ui/dialogs/HgzColorDialog.kt"
assert not dialogo.exists(), "El selector ya estaba aplicado"
cambios = {}

def cambiar(f, patron, nuevo):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    t2, n = re.subn(patron, lambda m: nuevo(m), t, count=1)
    assert n, f"No encontrado en {f.name}: {patron}"
    cambios[f] = t2

h = java / "helpers/ThemeHelper.kt"
cambiar(h, r'"my" -> R\.style\.BaseTheme', lambda m: m[0] + '\n            "custom" -> R.style.Theme_Purple')
cambiar(h, r'if \(accentColor == "my"\) DynamicColors\.applyToActivityIfAvailable\(activity\)',
        lambda m: m[0] + '''
        if (accentColor == "custom") {
            val options = com.google.android.material.color.DynamicColorsOptions.Builder()
                .setContentBasedSource(getCustomColor())
                .build()
            DynamicColors.applyToActivityIfAvailable(activity, options)
        }''')
cambiar(h, r'    fun applyDialogActivityTheme', lambda m: '''    fun getCustomColor(): Int {
        val hex = PreferenceHelper.getString("custom_color", "#8B1DFF")
        return runCatching { Color.parseColor(hex) }.getOrDefault(Color.parseColor("#8B1DFF"))
    }

''' + m[0])

a = java / "ui/preferences/AppearanceSettings.kt"
cambiar(a, r'        val changeIcon = ', lambda m: '''        val customColor = findPreference<Preference>("custom_color_picker")
        customColor?.isVisible = DynamicColors.isDynamicColorAvailable()
        customColor?.setOnPreferenceClickListener {
            com.github.libretube.ui.dialogs.HgzColorDialog().show(childFragmentManager, "color")
            true
        }

''' + m[0])

x = base / "res/xml/appearance_settings.xml"
cambiar(x, r'[ \t]*<Preference\s+android:icon="@drawable/ic_frame"', lambda m: '''        <Preference
            android:icon="@drawable/ic_color"
            app:key="custom_color_picker"
            app:title="@string/custom_color_title" />

''' + m[0])

s = base / "res/values/strings.xml"
cambiar(s, r'</resources>', lambda m: '''    <string name="color_custom" translatable="false">Personalizado</string>
    <string name="custom_color_title" translatable="false">Color e intensidad</string>
''' + m[0])

arr = base / "res/values/array.xml"
if not arr.exists():
    arr = next(f for f in (base / "res/values").glob("*.xml") if 'name="accentsValue"' in f.read_text(encoding="utf-8"))
cambiar(arr, r'(?s)name="accents">.*?(?=\s*</string-array>)', lambda m: m[0] + "\n        <item>@string/color_custom</item>")
cambiar(arr, r'(?s)name="accentsValue">.*?(?=\s*</string-array>)', lambda m: m[0] + "\n        <item>custom</item>")

cambiar(h, r"R\.attr\.colorPrimaryDark\)", lambda m: "R.attr.colorPrimary)")

KOTLIN = '''package com.github.libretube.ui.dialogs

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
                requireActivity().recreate()
            }
            .create()
    }
}
'''
for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
dialogo.write_text(KOTLIN, encoding="utf-8")
print("LISTO")
