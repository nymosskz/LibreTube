import pathlib
f = pathlib.Path("app/src/main/java/com/github/libretube/helpers/HgzBackground.kt")
assert f.exists(), "Ejecuta esto en la carpeta principal del repo"
t = f.read_text(encoding="utf-8")
assert "fun tint(" not in t, "El fondo de color ya estaba aplicado"

def cambiar(viejo, nuevo):
    global t
    assert viejo in t, f"No encontrado: {viejo}"
    t = t.replace(viejo, nuevo, 1)

cambiar("    fun apply(activity", '''    fun tint(context: Context, lift: Float = 0f): Int {
        val hsv = FloatArray(3)
        Color.colorToHSV(ThemeHelper.getCustomColor(), hsv)
        if (ThemeHelper.isDarkMode(context)) {
            hsv[1] = hsv[1] * 0.75f
            hsv[2] = 0.17f + lift
        } else {
            hsv[1] = hsv[1] * (0.10f + lift)
            hsv[2] = 0.99f
        }
        return Color.HSVToColor(hsv)
    }

    fun apply(activity''')

cambiar("        if (!file(activity).exists()) return\n        val bitmap = BitmapFactory.decodeFile(file(activity).path) ?: return\n",
'''        val bitmap = if (file(activity).exists()) {
            BitmapFactory.decodeFile(file(activity).path)
        } else {
            null
        }
        val pure = PreferenceHelper.getBoolean(
            com.github.libretube.constants.PreferenceKeys.PURE_THEME,
            false
        )
        if (bitmap == null && pure) return
''')

cambiar("val color = ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)",
        "val color = if (pure) {\n            ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)\n        } else {\n            tint(activity)\n        }")

cambiar("activity.window.setBackgroundDrawable(CropDrawable(bitmap, overlay, zoom(), posX(), posY()))",
'''activity.window.setBackgroundDrawable(
            if (bitmap != null) {
                CropDrawable(bitmap, overlay, zoom(), posX(), posY())
            } else {
                android.graphics.drawable.ColorDrawable(color)
            }
        )''')

cambiar("if (child is BottomNavigationView) child.background?.mutate()?.alpha = 180",
'''if (child is BottomNavigationView) {
                if (!pure) child.setBackgroundColor(tint(activity, 0.05f))
                if (bitmap != null) child.background?.mutate()?.alpha = 180
            }''')

f.write_text(t, encoding="utf-8")
print("LISTO")
