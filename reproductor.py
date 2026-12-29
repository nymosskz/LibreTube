import pathlib, re
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
cambios = {}

def cambiar(ruta, patron, nuevo):
    f = base / ruta
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    t2, n = re.subn(patron, lambda m: nuevo, t, count=1)
    assert n, f"No encontrado en {ruta}: {patron}"
    cambios[f] = t2

for ruta in ("res/layout/fragment_player.xml", "res/layout-land/fragment_player.xml"):
    cambiar(ruta, r'app:surface_type="surface_view"', 'app:surface_type="texture_view"')

pf = "java/com/github/libretube/ui/fragments/PlayerFragment.kt"
cambiar(pf, r'[ \t]*binding\.player\.videoSurfaceView\?\.let \{ v -> v\.visibility = [^\n]*\n', '')
cambiar(pf, r'(?s)val surfaceView =\s*binding\.player\.videoSurfaceView as\? SurfaceView.*?\}, handler\)\n',
'''val textureView = binding.player.videoSurfaceView as? android.view.TextureView
                ?: return@setOnClickListener
            screenshotBitmap = textureView.bitmap ?: return@setOnClickListener
            val currentPosition = playerController.currentPosition.toFloat() / 1000
            openScreenshotFile.launch("${streams.title}-${currentPosition}.png")
''')

cambiar(pf, r'(?s)if \(resources\.configuration\.orientation == Configuration\.ORIENTATION_PORTRAIT\) \{\s*LinearLayoutManager\.HORIZONTAL\s*\} else \{\s*LinearLayoutManager\.VERTICAL\s*\},',
        'LinearLayoutManager.VERTICAL,')
cambiar("res/layout/fragment_player.xml",
        r'android:id="@\+id/related_rec_view"\s+android:layout_width="wrap_content"',
        'android:id="@+id/related_rec_view"\n                android:layout_width="match_parent"')

for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
print("LISTO")
