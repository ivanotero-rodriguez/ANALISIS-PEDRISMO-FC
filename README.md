# Pedrismo FC: análisis de la temporada

Análisis del Pedrismo y de su grupo de fútbol 7 municipal de Madrid con **pandas, numpy, seaborn y matplotlib**.

Temporada **2026/27**, Vicálvaro, domingo tarde, Margot 2. La fuente principal son los CSV oficiales del Ayuntamiento de Madrid. El primer corte abarca seis jornadas: 28 partidos finalizados, dos resultados por incomparecencia y seis descansos, con cinco partidos disputados por el Pedrismo.

La referencia histórica incorpora **2025/26**, Moratalaz, domingo mañana, grupo 2, también desde los CSV oficiales: 106 partidos finalizados, cuatro resultados por incomparecencia y 22 descansos. El Pedrismo disputó veinte partidos y acabó tercero con 37 puntos.

**Actualización del 16 de diciembre de 2026:** victoria 4–2 ante Yayo Vallekano en J7, confirmada por el equipo mediante vídeo. El CSV municipal aún mantiene ese encuentro pendiente (R); el marcador se conserva por separado y se identifica en el análisis. El balance analizado es de **6 partidos, 3 victorias, 1 empate, 2 derrotas, 10 puntos, 21 GF y 19 GC**. La clasificación municipal de la descarga sigue reflejando cinco partidos y siete puntos para el Pedrismo.

En J7 se registran 16 tiros propios (10 a puerta), 8 recibidos (4 a puerta) y cuatro córners por equipo. El desglose completo de tiros por zona queda pendiente. Los dos goles recibidos fueron desde fuera del área: uno en F2 y otro en F3.

El registro temporal divide los 50 minutos en cuatro franjas iguales de 12:30. Solo J7 tiene localizados todos los goles recibidos; la distribución es **0, 1, 1 y 0**. Los partidos anteriores sin registrar quedan fuera, y esta muestra no permite atribuir los goles al cansancio.

![Goles recibidos por franja](graficos/11_goles_por_franja.png)

**Resumen del corte inicial: consulta del 7 de diciembre de 2026.** Las cifras y comentarios de este README documentan ese corte. El notebook recalcula las tablas y las lecturas numéricas para el periodo seleccionado y muestra la fecha de las fuentes utilizadas. Las figuras enlazadas se regeneran con su última ejecución.

## Balance del Pedrismo

| Partidos | Victorias | Empates | Derrotas | Puntos | Goles a favor | Goles en contra |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 2 | 1 | 2 | 7 | 17 | 17 |

El análisis sigue los resultados del equipo, su evolución en puntos y las diferencias respecto al grupo. También recoge tiros, precisión y córners.

Los resultados y las clasificaciones de ambas temporadas se importan de los CSV municipales. Los tiros y córners propios proceden de **recuerdos aproximados del equipo**. Los tiros totales, a puerta, desde dentro del área y córners en contra proceden de **los vídeos revisados por el equipo**. La procedencia se conserva por métrica en el dataset.

Recuentos propios del primer corte:

| Jornada | Tiros totales | A puerta |
|---|---:|---:|
| J1 | 10 | 6 |
| J2 | 7 | 3 |
| J3 | 12 | 10 |
| J4 | 10 | 6 |
| J5 | 11 | 7 |

## Registros defensivos

Los registros de vídeo permiten estudiar el volumen y la localización de los tiros recibidos, además de los resultados.

| Registro en los cinco partidos | Total | Procedencia |
|---|---:|---|
| Tiros recibidos | 60 | Vídeo |
| Tiros recibidos a puerta | 39 | Vídeo |
| Tiros recibidos desde dentro del área | 33 | Vídeo |
| Córners en contra | 17 | Vídeo |

![Localización de los tiros recibidos](graficos/10_localizacion_tiros_recibidos.png)

El 55 % de los tiros recibidos se produce desde dentro del área. J2 y J4 presentan las mayores proporciones interiores: 10/14 y 8/12, respectivamente. Son situaciones a revisar junto con las secuencias de juego, la expulsión de J2 y la disponibilidad de jugadores en J4. La zona de tiro aporta contexto, pero no mide por sí sola la calidad de la ocasión.

## Contexto del equipo

Esta temporada hemos cambiado las posiciones de algunos jugadores, contamos con una plantilla más corta y percibimos un nivel de liga más exigente. Este contexto acompaña la lectura de los resultados. Su efecto no puede aislarse todavía sin posiciones, alineaciones, minutos y rotaciones por partido.

## Análisis

[Notebook del análisis](analisis_pedrismo.ipynb)

La importación selecciona el grupo mediante sus códigos oficiales de temporada, competición, fase y grupo. Los originales completos se conservan en `datos/originales`, junto con la fecha de consulta y sus huellas SHA-256. El notebook utiliza esa copia local y prepara las tablas del grupo como DataFrames en memoria.

En ambas temporadas, las tasas de juego y las trayectorias excluyen resultados administrativos. El histórico usa F; la temporada actual añade los marcadores confirmados por el equipo que siguen pendientes de publicación, identificados expresamente. Los dos 3–0 por incomparecencia de J6 actual y los cuatro resultados administrativos históricos quedan fuera de esas tasas. La clasificación oficial se presenta por separado y conserva sus puntos y balances publicados: Nuitingham Forest FC figura con 1 punto y Esfinter de Milan con −1 en el corte actual. Los puntos oficiales pueden incorporar ajustes administrativos. Los puntos 3/1/0 de las figuras describen rendimiento en partidos disputados, incluidos los confirmados por el equipo y no sustituyen esa clasificación.

![Ataque y defensa en el grupo](graficos/02_ataque_defensa.png)

![Resultados del Pedrismo](graficos/01_resultados_pedrismo.png)

## Comparación histórica

Los primeros cinco partidos jugados de 2025/26 corresponden a J1, J3, J4, J5 y J6. Los de 2026/27, a J1–J5. Los descansos quedan fuera del recuento.

| Primeros cinco partidos | V–E–D | Puntos | Puntos/PJ | GF | GC | GF/PJ | GC/PJ |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025/26 | 4–1–0 | 13 | 2,60 | 15 | 6 | 3,00 | 1,20 |
| 2026/27 | 2–1–2 | 7 | 1,40 | 17 | 17 | 3,40 | 3,40 |

![Comparación de arranques](graficos/08_comparacion_arranques.png)

El notebook incluye los resultados frente a cada rival, su posición final histórica y una referencia provisional de los rivales actuales. Los primeros cinco rivales de 2025/26 terminaron 5.º, 8.º, 9.º, 6.º y 4.º según la clasificación oficial. Esa clasificación aporta contexto retrospectivo, sin establecer una equivalencia de dificultad entre grupos.

![Trayectoria de ambas temporadas](graficos/09_trayectoria_temporadas.png)

## Lectura provisional

Comentario del **7 de diciembre de 2026**, referido a los primeros cinco partidos de cada temporada.

- **El cambio principal está en los goles recibidos:** pasan de 6 a 17, mientras los propios suben de 15 a 17. El balance de puntos pasa de 13 a 7. La prioridad de observación es identificar cómo y cuándo encajamos.
- **La J2 influye en el balance:** aporta 6 de los 17 goles recibidos. En los otros cuatro partidos se reciben 11 (2,75 por partido). La sensibilidad sin J2 no estima qué habría pasado sin expulsión.
- **La diferencia también aparece respecto al grupo de cada año:** 1,20 GC/PJ frente a 3,49 del resto en el arranque histórico; 3,40 frente a 3,09 en el actual. Las referencias se cortan en la fecha del quinto partido propio y ponderan por apariciones equipo-partido.
- **El arranque no resume una temporada:** tras los 13 puntos iniciales del año pasado llegaron 24 en los quince partidos restantes. El cierre fue de 37 puntos en veinte partidos, 1,85 por encuentro.

Los registros de vídeo sitúan el foco defensivo en las llegadas al área, especialmente en J2 y J4. El desgaste final, el balón parado y el origen de las ocasiones quedan como hipótesis que necesitan minutos y acciones etiquetadas. El análisis del ataque utiliza recuerdos aproximados, mientras la comparación histórica utiliza resultados oficiales al no disponer de registros de tiros de la temporada anterior.

## Preguntas y visualizaciones

| Pregunta | Visualización | Datos |
|---|---|---|
| ¿Qué marcador y margen tuvo cada partido? | Puntos pareados de goles propios y rivales, con marcador | Resultados publicados |
| ¿Dónde está el Pedrismo en ataque y defensa? | Dispersión GF/PJ frente a GC/PJ, con referencias y PJ | Resultados publicados |
| ¿Cómo rinde cada equipo con distinta exposición? | Puntos 3/1/0 por partido finalizado, escala 0–3 y referencia ponderada | Partidos disputados, con procedencia identificada y sin incomparecencias |
| ¿Cómo cambia el rendimiento con los partidos? | PPG acumulados frente a mediana y P25–P75 del resto a igual número de encuentros | Resultados publicados |
| ¿Cómo se distribuyen los resultados por jornada? | Matriz V/E/D con marcadores, descansos e incomparecencias explícitos | CSV municipal |
| ¿Qué hay detrás de las medias local/visitante? | Todos los partidos en diferencia de goles, con rival y media | Resultados publicados |
| ¿Cuánto se tira y qué parte va a puerta? | Desglose de tiros propios y rivales, escala compartida y fracciones | Registros con procedencia por dato |
| ¿Desde dónde nos tiran en cada partido? | Tiros recibidos desde dentro y fuera del área, con recuentos y proporción interior | Vídeos revisados por el equipo |
| ¿Qué cambia entre los dos arranques? | Puntos/PJ, GF/PJ y GC/PJ en paneles separados, con cinco encuentros por temporada | Resultados publicados |
| ¿Cómo se relaciona el arranque con el cierre anterior? | Trayectorias de PPG acumulados por partido jugado, sin extrapolación | Resultados publicados |

La comparación exacta con las medias del resto se conserva como tabla. Los córners y las zonas de tiro permanecen en el detalle del equipo.

| Archivo | Contenido |
|---|---|
| [importacion.py](importacion.py) | Descarga, selección del grupo y normalización de los CSV municipales |
| [analisis.py](analisis.py) | Lectura de datos, preparación de tablas y cálculo de métricas |
| [graficos.py](graficos.py) | Gráficos con seaborn y matplotlib, con una función por gráfico |
| [Notebook](analisis_pedrismo.ipynb) | Tablas, gráficos y comentarios del análisis |
| `datos/` | Datasets y procedencia de los datos |
| `graficos/` | Imágenes de las once figuras |

## Datos

- [Estadísticas del Pedrismo](datos/estadisticas_pedrismo.csv): tiros, zonas de tiro y córners.
- [CSV original de partidos](datos/originales/partidos_municipales.csv) y [CSV original de clasificaciones](datos/originales/clasificacion_municipales.csv): descargas completas, sin alterar sus bytes.
- [CSV original de partidos 2025/26](datos/originales/partidos_2025_26_municipales.csv) y [CSV original de clasificaciones 2025/26](datos/originales/clasificacion_2025_26_municipales.csv): descargas históricas completas.
- [Fuentes](datos/fuentes.json) y [contexto de los encuentros](datos/contexto_equipo.json).

Los calendarios y las clasificaciones de los dos grupos se obtienen directamente de los originales al ejecutar el notebook. Las tablas preparadas permanecen en memoria; los gráficos se guardan en `graficos/`.

La temporada actual procede del [portal de datos abiertos del Ayuntamiento de Madrid](https://datos.madrid.es/dataset/211549-0-juegos-deportivos-actual), con última consulta el 16 de diciembre de 2026 y actualización publicada del 14 de diciembre de 2026. Los recursos de [partidos](https://datos.madrid.es/dataset/211549-0-juegos-deportivos-actual/resource/211549-0-juegos-deportivos-actual-csv) y [clasificaciones](https://datos.madrid.es/dataset/211549-0-juegos-deportivos-actual/resource/211549-2-juegos-deportivos-actual-csv) tienen licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Se normalizan espacios y tipos y se conserva la distinción entre finalizados, incomparecencias, descansos y pendientes.

El histórico procede de los CSV oficiales de [partidos 2025/26](https://datos.madrid.es/dataset/300257-0-deportes-colectivos-historico/resource/300257-45-deportes-colectivos-historico) y [clasificaciones 2025/26](https://datos.madrid.es/dataset/300257-0-deportes-colectivos-historico/resource/300257-43-deportes-colectivos-historico), consultados el 7 de diciembre de 2026. Se conservan las posiciones, los puntos y los balances publicados. Los ajustes administrativos no se reconstruyen a partir de los marcadores.

La muestra inicial es de cinco partidos del Pedrismo y los rivales son distintos. Las comparaciones describen el periodo; no establecen causas ni predicen resultados.

## Criterios de comparación

Las medias de rendimiento del grupo ponderan por partidos con marcador publicado o confirmado por el equipo y excluyen descansos e incomparecencias. La trayectoria compara a igual número de partidos, no a igual jornada. Su banda representa dispersión entre equipos, no un intervalo de confianza. Las gráficas de local/visitante muestran las observaciones individuales y no ajustan por fuerza del rival.

En la comparación histórica, la referencia de cada grupo llega a la fecha del quinto partido propio: 30/11/2025 y 22/11/2026. La tabla de rivales actuales se identifica por separado como provisional mediante la fecha de consulta de la clasificación descargada; no reconstruye una clasificación pasada. Las tasas de los rivales incluyen sus enfrentamientos contra el Pedrismo. La clasificación final anterior es información retrospectiva y no se usa como predictor. Las fechas son las de jornada publicadas; un aplazamiento necesitaría su fecha efectiva. Las comparaciones utilizan partidos, sin asumir la misma duración histórica ni disponibilidad de plantilla. No se han añadido tiros o córners históricos.

Los puntos de la clasificación pueden diferir de la suma de puntos por marcador. Las incomparecencias son compatibles con descuentos administrativos; el CSV no detalla cada resolución y no se atribuyen automáticamente todas las diferencias a una única causa.

Los registros propios se contrastan con el calendario completo mediante identificador, jornada y rival. Los recuentos admiten ausencias, pero rechazan valores negativos, fracciones e inconsistencias entre tiros totales y sus desgloses.

Las pruebas de regresión se ejecutan desde la raíz con `python -m unittest discover -s tests -v`. Comprueban identificadores, recuentos, datos ausentes y etiquetas de las figuras sin modificar los CSV.

Los [resultados confirmados por el equipo](datos/resultados_equipo.csv) completan el análisis mientras se publican en la fuente municipal, sin modificar los originales. El [registro por gol](datos/goles_pedrismo.csv) admite lado, franja, zona y procedencia. La clasificación oficial se mantiene separada.

En el registro por gol, `numero_gol` cuenta el orden dentro de cada lado (a favor o en contra). Las franjas identifican el tramo dentro de su parte; los cuatro goles propios de J7 aún no tienen localización temporal registrada.
