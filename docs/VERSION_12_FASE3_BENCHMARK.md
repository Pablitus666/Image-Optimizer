# IMAGE OPTIMIZER v12 — FASE 3
## Benchmark de escalabilidad y memoria

### Propósito

Medir el comportamiento de la versión v12 ya validada en Windows al procesar lotes de 10, 50 y 100 imágenes. La FASE 3 es instrumental: añade una herramienta externa de medición y documentación; no altera el motor de procesamiento ni la interfaz gráfica.

### Indicadores

- Tiempo total de cada lote (proceso CLI completo).
- Tiempo medio por imagen, a partir del CSV que ya genera la aplicación.
- Pico de memoria Working Set del proceso Python en Windows, obtenido con `GetProcessMemoryInfo` (sin instalar `psutil`).
- Número de imágenes entre 20 y 50 megapíxeles.
- Archivos de salida existentes, decodificables y con dimensiones coincidentes con el CSV.
- Código de salida de la CLI y errores reportados.
- Integridad SHA-256 de cada original antes y después de procesar.

### Preparar las imágenes

1. Crea una carpeta plana dedicada al benchmark, por ejemplo `D:\Fotos_Benchmark`.
2. Coloca al menos 100 imágenes compatibles en ella. Para medir alta resolución, incluye fotografías reales de 20 a 50 MP distribuidas entre los primeros 100 nombres alfabéticos.
3. No pongas resultados, subcarpetas ni originales que no quieras usar en la prueba dentro de esa carpeta.
4. El script ordena los archivos por nombre y toma los primeros 10, 50 y 100 para cada lote. Antes de ejecutarlo, revisa ese orden para asegurarte de que las fotografías de alta resolución estén incluidas.

### Ejecutar en Windows 11

Desde PowerShell, en la raíz del proyecto v12:

```powershell
python tools/benchmark_scalability.py `
  --input "D:\Fotos_Benchmark" `
  --work-dir "D:\Benchmark_IMAGE_OPTIMIZER_v12"
```

Valores predeterminados: lotes 10/50/100, salida WebP, calidad inicial 85 y método 6. Para cambiar calidad o método:

```powershell
python tools/benchmark_scalability.py --input "D:\Fotos_Benchmark" --work-dir "D:\Benchmark_IMAGE_OPTIMIZER_v12" --quality 90 --method 6
```

Cada ejecución requiere una carpeta `--work-dir` nueva: el script no sobrescribe resultados anteriores. El directorio de resultados debe estar fuera de la carpeta de entrada.

### Archivos generados

- `benchmark_resumen.csv`: comparación de los lotes.
- `benchmark_resultados.json`: resumen completo, incluidos diagnósticos.
- `lote_10`, `lote_50`, `lote_100`: entradas de prueba, salidas WebP, CSV detallado y `consola.log` de cada ejecución.

Las entradas de prueba se crean mediante hard links cuando Windows lo permite; si no, se copian. Los originales no se modifican. SHA-256 se calcula antes y después para verificarlo.

### Criterios de interpretación

- `resultado = OK` requiere código de salida cero, una fila CSV por imagen, ausencia de errores de procesamiento/salida y originales idénticos por SHA-256.
- `correctas_y_verificadas` cuenta las salidas creadas que se pudieron abrir/verificar y cuyas dimensiones coinciden con el CSV. Las imágenes omitidas por las políticas existentes no se consideran archivos corruptos.
- `ram_maxima_working_set_mb` representa el pico de Working Set del proceso CLI de Python, no el consumo total del equipo. Debe estar informado en Windows; si aparece vacío, la medición de RAM no se obtuvo y no se debe sacar una conclusión de memoria.
- La métrica `imagenes_20_a_50_mp` confirma cuántas fotografías de ese rango entraron realmente en cada lote. Si es cero, la prueba de alta resolución está pendiente.
- Los tiempos dependen de CPU, disco, formato, dimensiones y contenido. Comparar resultados solo en el mismo equipo y con la misma configuración.

### Restricciones de esta fase

No se añade paralelismo, no se cambia la compresión adaptativa, no se modifica el comportamiento de la GUI y no se reescribe el procesador. Las decisiones de optimización posteriores dependerán de las mediciones obtenidas en el equipo Windows del usuario.
