import pathlib
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube/services"
cambios = {}

def cambiar(f, viejo, nuevo):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    assert viejo in t, f"No encontrado en {f.name}: {viejo}"
    cambios[f] = t.replace(viejo, nuevo, 1)

a = java / "AbstractPlayerService.kt"
assert "nextRelatedId" not in a.read_text(encoding="utf-8"), "Ya estaba aplicado"
cambiar(a, "navigateVideo(PlayingQueue.getNext() ?: return)",
        "navigateVideo(PlayingQueue.getNext() ?: nextRelatedId() ?: return)")
cambiar(a, "navigateVideo(PlayingQueue.getPrev() ?: return)", """val previous = PlayingQueue.getPrev()
                if (previous != null) navigateVideo(previous) else exoPlayer?.seekTo(0)""")
cambiar(a, "    private fun handlePlayerAction(event: PlayerEvent) {",
        """    open fun nextRelatedId(): String? = null

    private fun handlePlayerAction(event: PlayerEvent) {""")

o = java / "OnlinePlayerService.kt"
cambiar(o, "    override fun navigateVideo(videoId: String) {",
        """    override fun nextRelatedId(): String? =
        streams?.relatedStreams
            ?.firstOrNull { !it.isLive && it.url != null && !PlayingQueue.contains(it) }
            ?.url?.toID()

    override fun navigateVideo(videoId: String) {""")
if "import com.github.libretube.extensions.toID\n" not in cambios[o]:
    cambios[o] = cambios[o].replace("\nimport ", "\nimport com.github.libretube.extensions.toID\nimport ", 1)

for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")

# Icono pequeño de la notificación: tu triángulo
(base / "res/drawable/ic_launcher_lockscreen.xml").write_text('''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#000"
        android:fillType="evenOdd"
        android:pathData="M3,4.5C3,2.6 5,1.4 6.7,2.3L20.6,9.8C22.4,10.7 22.4,13.3 20.6,14.2L6.7,21.7C5,22.6 3,21.4 3,19.5ZM7.5,7.8L7.5,16.2L15.3,12Z" />
</vector>
''', encoding="utf-8")
print("LISTO")
