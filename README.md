# Continuidad de inventario entre cierres

Compara la existencia final de un día con la inicial del siguiente por depósito y producto. Señala diferencias de cantidad, claves repetidas y productos que aparecen en un solo corte.

## CSV de entrada

`cierre.csv` contiene las existencias finales y `apertura.csv` las iniciales. Ambos llevan los mismos encabezados.

```csv
fecha,deposito,producto,cantidad
```

Cada archivo debe tener una sola fecha en formato `AAAA-MM-DD`. La apertura debe corresponder al día calendario siguiente al cierre.

## Cómo ejecutarlo

Desde la carpeta del programa, usa Python 3 y archivos CSV en UTF-8 separados por comas.

```bash
python3 continuidad_inventario.py cierre.csv apertura.csv > continuidad.csv
```
