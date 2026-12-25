home = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/HomeScreen.kt'
fondo = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme/HgzBackground.kt'
h = open(home, encoding='utf-8').read()
f = open(fondo, encoding='utf-8').read()
anchor = '            header = { horizontalShelves ->\n'
old = 'valueRange = 0.2f..0.9f,'
assert h.count(anchor) == 1 and 'hgz_saludo' not in h and f.count(old) == 1, 'No se pudo aplicar'
greeting = '''                item(key = "hgz_saludo") {
                    val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY)
                    val saludo =
                        when (hour) {
                            in 5..11 -> "¡Buenos días!"
                            in 12..18 -> "¡Buenas tardes!"
                            else -> "¡Buenas noches!"
                        }
                    Text(
                        text = "$saludo Bienvenido a HGZ Music",
                        style = MaterialTheme.typography.headlineSmall,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
                    )
                }
'''
open(home, 'w', encoding='utf-8').write(h.replace(anchor, anchor + greeting))
open(fondo, 'w', encoding='utf-8').write(f.replace(old, 'valueRange = 0f..0.95f,'))
print('LISTO')
