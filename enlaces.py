import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
TELEGRAM = "https://t.me/nymosskz"
INSTAGRAM = "https://instagram.com/hgz_dev"
GITHUB = "https://github.com/nymosskz"
WEB = "https://hgz-dev.xyz"
java = base / "java/com/github/libretube/ui/activities"
cambios = {}

def cambiar(f, viejo, nuevo):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    assert viejo in t, f"No encontrado en {f.name}: {viejo}"
    cambios[f] = t.replace(viejo, nuevo, 1)

def tarjeta(f, ident, texto=None, icono=None, ocultar=False):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    patron = rf'(?s)android:id="@\+id/{ident}".*?</com\.google\.android\.material\.card\.MaterialCardView>'
    m = re.search(patron, t)
    assert m, f"No se encontró la tarjeta {ident}"
    b = m[0]
    if ocultar:
        b = b.replace(f'@+id/{ident}"', f'@+id/{ident}"\n            android:visibility="gone"', 1)
    if texto:
        b = re.sub(r'android:text="[^"]*"', f'android:text="{texto}"', b)
    if icono:
        b = re.sub(r'drawableStartCompat="[^"]*"', f'drawableStartCompat="@drawable/{icono}"', b)
        b = re.sub(r'\s+app:drawableTint="[^"]*"', "", b)
    cambios[f] = t[:m.start()] + b + t[m.end():]

about = java / "AboutActivity.kt"
cambiar(about, "setupCard(binding.donate, DONATE_URL)", f'setupCard(binding.donate, "{TELEGRAM}")')
cambiar(about, "setupCard(binding.website, WEBSITE_URL)", f'setupCard(binding.website, "{WEB}")')
cambiar(about, "setupCard(binding.piped, PIPED_GITHUB_URL)", f'setupCard(binding.piped, "{INSTAGRAM}")')
cambiar(about, "setupCard(binding.github, GITHUB_URL)", f'setupCard(binding.github, "{GITHUB}")')

xml = base / "res/layout/activity_about.xml"
tarjeta(xml, "donate", "Telegram", "ic_share")
tarjeta(xml, "piped", "Instagram", "ic_awesome")
tarjeta(xml, "translate", ocultar=True)

cambiar(java / "HelpActivity.kt", "setupCard(binding.matrix, MATRIX_URL)", f'setupCard(binding.matrix, "{TELEGRAM}")')
ayuda = base / "res/layout/activity_help.xml"
tarjeta(ayuda, "matrix", "Telegram", "ic_share")
for ident in ("faq", "mastodon", "lemmy"):
    tarjeta(ayuda, ident, ocultar=True)

for d in ("ic_share", "ic_awesome"):
    assert list((base / "res").glob(f"drawable*/{d}.xml")), f"Falta el icono {d}"
for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
print("LISTO")
