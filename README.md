# tanque-lleno-data

Precios de combustible por estación en Argentina, para la app Tanque Lleno.

Cada 2 horas, un workflow de GitHub Actions consulta el dataset oficial "Precios en Surtidor –
Resolución 314/2016" de la Secretaría de Energía ([datos.energia.gob.ar](https://datos.energia.gob.ar)).
Si hay una versión nueva, la valida y publica en GitHub Pages:

- [`manifest.json`](https://franbazan11.github.io/tanque-lleno-data/manifest.json): versión y dirección del CSV, con la misma forma que la respuesta del catálogo oficial.
- [`precios.csv`](https://franbazan11.github.io/tanque-lleno-data/precios.csv): una fila por estación y combustible (precio diurno, el más reciente).

Si el archivo oficial no pasa la validación (faltan columnas o hay menos de 3.000 estaciones), no se
publica nada. Cada versión es un commit, así que el historial queda en git.

Fuente: Secretaría de Energía de la Nación. Datos publicados bajo licencia abierta del portal.
