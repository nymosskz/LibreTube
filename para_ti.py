import pathlib
base = pathlib.Path("app/src/main")
assert base.is_dir(), "Ejecuta esto en la carpeta principal del repo"
java = base / "java/com/github/libretube"
cambios = {}

def cambiar(f, viejo, nuevo):
    t = cambios.get(f) or f.read_text(encoding="utf-8")
    assert viejo in t, f"No encontrado en {f.name}: {viejo}"
    cambios[f] = t.replace(viejo, nuevo, 1)

vm = java / "ui/models/HomeViewModel.kt"
assert "loadTrendingFallback" not in vm.read_text(encoding="utf-8"), "Para ti ya estaba aplicado"
cambiar(vm, "import com.github.libretube.extensions.runSafely\n",
        "import com.github.libretube.extensions.runSafely\nimport com.github.libretube.extensions.toID\n")
cambiar(vm, "    private suspend fun loadTrending(context: Context) {", '''    var isPersonal = false
        private set

    private suspend fun recommendations(): List<StreamItem> = withContext(Dispatchers.IO) {
        val history = runCatching {
            UserDataRepositoryHelper.userDataRepository
                .getWatchHistory(50, null, WatchHistoryStatus.ALL)
                .first.map { it.video }
        }.getOrDefault(emptyList())
        val seen = history.mapNotNull { it.url?.toID() }.toSet()

        val lists = history.mapNotNull { it.url?.toID() }.take(5).map { id ->
            async {
                runCatching { MediaServiceRepository.instance.getStreams(id).relatedStreams }
                    .getOrDefault(emptyList())
            }
        }.awaitAll()

        (0 until (lists.maxOfOrNull { it.size } ?: 0))
            .flatMap { index -> lists.mapNotNull { it.getOrNull(index) } }
            .filter { it.type == null || it.type == StreamItem.TYPE_STREAM }
            .filter { !it.title.isNullOrBlank() && it.url != null }
            .distinctBy { it.url?.toID() }
            .filter { it.url?.toID() !in seen }
            .take(30)
    }

    private suspend fun loadTrending(context: Context) {
        val videos = recommendations()
        isPersonal = videos.isNotEmpty()
        if (!isPersonal) {
            loadTrendingFallback(context)
            return
        }
        val region = PreferenceHelper.getTrendingRegion(context)
        trending.updateIfChanged(
            Pair(TrendingCategory.GAMING, TrendsViewModel.TrendingStreams(region, videos))
        )
    }

    private suspend fun loadTrendingFallback(context: Context) {''')

home = java / "ui/fragments/HomeFragment.kt"
cambiar(home, """        trendsViewModel.setStreamsForCategory(
            category,
            TrendsViewModel.TrendingStreams(region, trendingStreams.streams)
        )
""", """        if (!homeViewModel.isPersonal) {
            trendsViewModel.setStreamsForCategory(
                category,
                TrendsViewModel.TrendingStreams(region, trendingStreams.streams)
            )
        }
""")
cambiar(home, "trendingAdapter.submitList(trendingStreams.streams.take(10))", """trendingAdapter.submitList(trendingStreams.streams.take(30))

        binding.trendingTV.text = if (homeViewModel.isPersonal) "Para ti" else "En tendencia"
        binding.trendingTV.setOnClickListener(null)
        binding.trendingTV.isClickable = false
        binding.trendingCategory.isGone = true
        binding.trendingRegion.isGone = true""")

main = java / "ui/activities/MainActivity.kt"
cambiar(main, "        binding.toolbar.title = ThemeHelper.getStyledAppName(this)\n",
        """        binding.toolbar.title = ThemeHelper.getStyledAppName(this)

        binding.toolbar.setNavigationIcon(R.drawable.hgz_menu)
        binding.toolbar.setNavigationOnClickListener { anchor ->
            androidx.appcompat.widget.PopupMenu(this, anchor).apply {
                menu.add("En tendencia")
                setOnMenuItemClickListener {
                    if (navController.currentDestination?.id != R.id.trendsFragment) {
                        navController.navigate(R.id.trendsFragment)
                    }
                    true
                }
                show()
            }
        }
""")

inicio = base / "res/layout/fragment_home.xml"
t = inicio.read_text(encoding="utf-8")
cambios[inicio] = t.replace('app:spanCount="2"', 'app:spanCount="1"')

for f, t in cambios.items():
    f.write_text(t, encoding="utf-8")
(base / "res/drawable/hgz_menu.xml").write_text('''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp" android:height="24dp"
    android:viewportWidth="24" android:viewportHeight="24"
    android:tint="?attr/colorOnSurface">
    <path android:fillColor="#FFFFFF" android:pathData="M3,6h18v2H3zM3,11h18v2H3zM3,16h18v2H3z" />
</vector>
''', encoding="utf-8")
print("LISTO")
