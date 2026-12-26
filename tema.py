import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
cambios = {}

def cambiar(ruta, patron, nuevo):
    f = base / ruta
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    t2, n = re.subn(patron, lambda m: nuevo, t)
    assert n, f"No encontrado en {ruta}: {patron}"
    cambios[f] = t2

helper = "java/com/github/libretube/helpers/ThemeHelper.kt"
cambiar(helper, r'(?s)var accentColor = PreferenceHelper\.getString\(PreferenceKeys\.ACCENT_COLOR, ""\).*?\n        \}\n', 'val accentColor = "custom"\n')
cambiar(helper, r'PreferenceKeys\.PURE_THEME,\s*true', 'PreferenceKeys.PURE_THEME,\n            false')

ajustes = "res/xml/appearance_settings.xml"
cambiar(ajustes, r'app:key="accent_color"', 'app:key="accent_color"\n            app:isPreferenceVisible="false"')
cambiar(ajustes, r'defaultValue="true"(?=\s+app:key="pure_theme")', 'defaultValue="false"')

dialogo = "java/com/github/libretube/ui/dialogs/HgzColorDialog.kt"
cambiar(dialogo, r'requireActivity\(\)\.recreate\(\)',
        'val app = requireContext()\n'
        '                androidx.core.app.ActivityCompat.recreate(requireActivity())\n'
        '                com.github.libretube.helpers.NavigationHelper.restartMainActivity(app)')

# Pantalla de arranque: tu logo sobre negro
cambiar("res/values/themes.xml", r'<item name="windowSplashScreenAnimatedIcon">@drawable/splash_icon</item>',
        '<item name="windowSplashScreenAnimatedIcon">@mipmap/ic_launcher_foreground</item>\n'
        '        <item name="windowSplashScreenBackground">@android:color/black</item>')
for carpeta in ("values-v31", "values-night-v31"):
    ruta = f"res/{carpeta}/themes.xml"
    cambiar(ruta, r'@drawable/splash_anim', '@mipmap/ic_launcher_foreground')
    f = base / ruta
    cambios[f] = cambios[f].replace("@android:color/white", "@android:color/black")

for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
print("LISTO")
