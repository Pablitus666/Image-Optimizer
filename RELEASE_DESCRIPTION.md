# 🖼️ IMAGE OPTIMIZER v12 — Professional Image Optimization

🎉 **Lanzamiento Estable — Herramienta Profesional de Optimización de Imágenes**

Esta versión consolida **IMAGE OPTIMIZER** como una herramienta local para optimización de imágenes por lotes, conversión entre formatos y generación de informes. El proyecto combina una arquitectura modular en Python con una interfaz gráfica moderna basada en PySide6 + Qt WebEngine y una interfaz CLI para automatizar procesos.

La aplicación permite aplicar perfiles configurables, generar variantes para escritorio y móvil, comparar imágenes mediante una vista previa y validar los archivos resultantes, manteniendo intactos los originales.

---

## 🔧 Innovaciones Técnicas en v12

Este lanzamiento reúne las capacidades actuales del proyecto:

- **Arquitectura Modular:** Separación de responsabilidades mediante los paquetes `core`, `engines`, `profiles`, `io`, `reports`, `services`, `gui` y `utils`.
- **Interfaz Gráfica Moderna:** GUI construida con PySide6 y Qt WebEngine, con interfaz web HTML, CSS y JavaScript.
- **Interfaz CLI:** Ejecución de lotes, consulta de perfiles y consulta de formatos desde la línea de comandos.
- **Motores de Formato:** Motores independientes para WebP, JPEG/JPG, PNG y AVIF cuando el códec está disponible.
- **Perfiles de Optimización:** Perfiles `gallery-main`, `gallery-extra`, `profile` y `custom`.
- **Variantes Desktop/Mobile:** Generación de salidas independientes para escritorio y móvil en los perfiles que lo contemplan.
- **Calidad Global:** Control de calidad que puede aplicarse a todas las variantes del perfil.
- **Vista Previa Comparativa:** Comparación de una muestra original y otra optimizada antes de iniciar el lote, limitada a 900 px por lado.
- **Gestión de Metadatos:** Opciones para conservar perfiles ICC, conservar EXIF y corregir la orientación EXIF.
- **Protecciones de Calidad:** Políticas para evitar resultados más pesados, omitir imágenes ya optimizadas y aplicar un umbral mínimo de ahorro.
- **No Sobrescritura:** Generación de nombres alternativos cuando el archivo de salida ya existe.
- **Validación de Salidas:** Comprobación del formato y las dimensiones de los archivos generados.
- **Cancelación Cooperativa:** Detención del procesamiento entre archivos y variantes sin interrumpir escrituras activas.
- **Procesamiento en Segundo Plano:** Worker basado en QThread para mantener la GUI receptiva.
- **Informes CSV:** Registro detallado de dimensiones, pesos, ahorro, perfil, variante, validación, errores y tiempos.
- **Estadísticas de Sesión:** Resumen de resultados y métricas acumuladas durante la sesión de la GUI.
- **Benchmark de Escalabilidad:** Herramienta para medir rendimiento y pico de Working Set del proceso en Windows.
- **Configuración Flexible:** Resolución de `config.json` para los modos desarrollo, portable e instalado.

---

## 🚀 Guía de Despliegue

Los componentes esenciales para la distribución se encuentran en la sección de **Assets** de cada Release:

### 🖥️ IMAGE OPTIMIZER (`IMAGE OPTIMIZER.exe`) 🏃

- **Estado:** Versión estable.
- **Uso:** Aplicación Windows empaquetada. Descargar y ejecutar.
- **Tecnología:** Python, PySide6, Qt WebEngine y Pillow.
- **Compilación:** PyInstaller mediante `image_optimizer.spec`.
- **Distribución:** Ejecutable de un solo archivo.
- **Interfaz:** Aplicación gráfica sin consola.
- **Salida:** Imágenes optimizadas y un informe `reporte_optimizacion.csv` en la carpeta seleccionada.

La disponibilidad de formatos puede depender de los códecs presentes en la distribución de Pillow. En particular, AVIF se habilita cuando el soporte correspondiente está disponible.

### 📦 Compilación local

Para generar el ejecutable desde el código fuente:

```powershell
pip install -r requirements.txt
pip install pyinstaller
pyinstaller image_optimizer.spec --clean --noconfirm
```

También puede utilizarse el script incluido:

```powershell
.\build_exe.bat
```

El archivo generado se encuentra en:

```text
dist\IMAGE OPTIMIZER.exe
```

### ⚙️ Configuración

- **Modo portable:** `config.json` junto al ejecutable.
- **Modo instalado:** `%APPDATA%\IMAGE OPTIMIZER\config.json`, cuando está presente el marcador `IMAGE_OPTIMIZER_INSTALLED`.
- **Modo desarrollo:** `config.json` en la raíz del proyecto.

La configuración de usuario existente no se sobrescribe durante la inicialización del modo instalado.

---

## ✨ Especificaciones de Software

- 🖥️ **Plataforma:** Windows.
- 🐍 **Lenguaje:** Python 3.10 o superior.
- 🖼️ **Procesamiento de imágenes:** Pillow 12.3.0 o superior.
- 🪟 **Interfaz gráfica:** PySide6 + Qt WebEngine.
- 🌐 **Interfaz visual:** HTML, CSS y JavaScript.
- 🧩 **Comunicación GUI/Python:** QWebChannel.
- 🧰 **Empaquetado:** PyInstaller.
- 📦 **Distribución:** Ejecutable Windows de un solo archivo.
- 🗂️ **Formatos de entrada:** JPG/JPEG, PNG, WebP y AVIF.
- 🔄 **Formatos de salida:** WebP, JPEG/JPG, PNG y AVIF cuando está disponible.
- 🧭 **Perfiles:** `gallery-main`, `gallery-extra`, `profile` y `custom`.
- 📐 **Redimensionamiento:** Límites de ancho y alto con proporción conservada.
- 🧪 **Vista previa:** Comparación original/optimizada con muestra de hasta 900 px por lado.
- 🧬 **Metadatos:** Conservación configurable de ICC y EXIF y corrección de orientación.
- 🛡️ **Protecciones:** No sobrescritura, control de resultados más pesados y omisión de imágenes ya optimizadas.
- ⏹️ **Cancelación:** Cancelación cooperativa de lotes.
- 📊 **Informes:** CSV detallado y resumen de resultados.
- ⏱️ **Métricas:** Tiempo por tarea, ahorro y porcentaje de reducción.
- 📈 **Benchmark:** Herramienta de escalabilidad con medición de Working Set en Windows.
- 🧪 **Pruebas:** Suite automatizada con pytest.

---

## 👨‍💻 Autor

**Walter Pablo Téllez Ayala**  
Software Developer  
📍 Bolivia 🇧🇴 <img src="https://flagcdn.com/w20/bo.png" width="20"/><br>
📧 pharmakoz@gmail.com

© 2026 — IMAGE OPTIMIZER

---

📥 **Descarga la aplicación** **`IMAGE OPTIMIZER.exe`** **en la sección Assets de la Release correspondiente.**
