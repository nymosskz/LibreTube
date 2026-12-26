import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"

def cambiar(ruta, viejo, nuevo, regex=False):
    f = base / ruta
    t = f.read_text(encoding="utf-8")
    t2, n = re.subn(viejo if regex else re.escape(viejo), nuevo, t)
    assert n, f"No encontrado en {ruta}: {viejo}"
    f.write_text(t2, encoding="utf-8")

temas = {
    "light": {"primary": "#8B1DFF", "onPrimary": "#FFFFFF",
              "primaryContainer": "#EBDCFF", "onPrimaryContainer": "#2A005C",
              "secondaryContainer": "#EBDCFF", "onSecondaryContainer": "#2A005C"},
    "dark": {"primary": "#8B1DFF", "onPrimary": "#FFFFFF",
             "primaryContainer": "#3D0A73", "onPrimaryContainer": "#EBDCFF",
             "secondaryContainer": "#2E1A47", "onSecondaryContainer": "#EBDCFF"},
}
for modo, colores in temas.items():
    for nombre, valor in colores.items():
        cambiar("res/values/colors.xml",
                rf'(name="purple_md_theme_{modo}_{nombre}">)#[0-9A-Fa-f]+',
                rf'\g<1>{valor}', True)

helper = "java/com/github/libretube/helpers/ThemeHelper.kt"
cambiar(helper, 'if (DynamicColors.isDynamicColorAvailable()) "my" else "blue"', '"purple"')
cambiar(helper, '"Libre<span', '"Hgz<span')
cambiar(helper, r"(PreferenceKeys\.PURE_THEME,\s*)false", r"\g<1>true", True)
x = base / "res/xml/appearance_settings.xml"
t = x.read_text(encoding="utf-8")
def puro(m):
    b = m.group(0)
    if '"pure_theme"' in b:
        b = b.replace('defaultValue="false"', 'defaultValue="true"')
    return b
x.write_text(re.sub(r"<[^<>]+>", puro, t), encoding="utf-8")
print("LISTO")
