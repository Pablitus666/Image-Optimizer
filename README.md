# IMAGE OPTIMIZER

**IMAGE OPTIMIZER** es una herramienta local para optimizar imágenes destinadas a páginas web. Permite procesar imágenes por lotes, redimensionarlas mediante perfiles configurables, convertirlas a diferentes formatos y generar informes detallados de los resultados.

El proyecto está desarrollado en **Python**, utiliza **Pillow** como motor de procesamiento y ofrece una interfaz gráfica moderna basada en **PySide6 + Qt WebEngine**, además de una interfaz de línea de comandos (CLI).

La arquitectura modular separa la carga, el procesamiento, los motores de codificación, los perfiles, la interfaz y los informes para facilitar el mantenimiento y la evolución del proyecto.

---

![Platform](https://img.shields.io/badge/platform-Windows-0078D6?style=flat&logo=windows&logoColor=white)
![Language](https://img.shields.io/badge/language-Python-3776AB?style=flat&logo=python&logoColor=white)
![Version](https://img.shields.io/badge/version-12-blue?style=flat)
![Architecture](https://img.shields.io/badge/architecture-Modular-informational?style=flat)
![Formats](https://img.shields.io/badge/formats-WebP%20%7C%20AVIF%20%7C%20JPEG%20%7C%20PNG-orange?style=flat)
![GUI](https://img.shields.io/badge/interface-PySide6%20%2B%20Qt%20WebEngine-41CD52?style=flat)
![CLI](https://img.shields.io/badge/interface-CLI-informational?style=flat)
![Reports](https://img.shields.io/badge/reports-CSV-success?style=flat)
![Status](https://img.shields.io/badge/status-Stable-brightgreen?style=flat)

---

![Social Preview](images/Preview.png)

---

## Características principales

- Optimización de imágenes por lotes.
- Interfaz gráfica moderna basada en **PySide6 + Qt WebEngine**.
- Interfaz de línea de comandos (CLI).
- Conversión a WebP, JPEG y PNG.
- Soporte AVIF cuando el códec correspondiente está disponible en la instalación de Pillow.
- Perfiles de optimización reutilizables y configurables.
- Variantes independientes para escritorio y móvil.
- Perfil personalizado con dimensiones, calidad y método de compresión configurables.
- Control global de calidad aplicado a las variantes del perfil.
- Redimensionamiento proporcional sin ampliar imágenes pequeñas.
- Comparación visual entre la imagen original y una muestra optimizada.
- Vista previa limitada a 900 px por lado para mantener una respuesta rápida.
- Conservación configurable de perfiles ICC y metadatos EXIF.
- Corrección de orientación a partir de los metadatos EXIF.
- Protección para evitar reemplazar originales o sobrescribir archivos existentes.
- Políticas para omitir imágenes que ya están optimizadas o cuyo resultado no aporta ahorro.
- Cancelación cooperativa del procesamiento por lotes.
- Seguimiento del progreso durante el procesamiento.
- Resumen de resultados y estadísticas acumuladas de la sesión en la GUI.
- Generación automática de informes CSV.
- Validación de los archivos generados.
- Gestión de errores por archivo para continuar con el resto del lote.
- Registro centralizado de eventos mediante logging.
- Herramienta de benchmark para evaluar escalabilidad y consumo de memoria.

---

## Formatos de imagen

### Formatos de entrada

El escáner reconoce los siguientes formatos:

- JPG / JPEG.
- PNG.
- WebP.
- AVIF.

La lista de extensiones puede configurarse desde `config.json`.

### Formatos de salida

| Formato | Motor | Características |
|---|---|---|
| WebP | `WebPEngine` | Compresión con pérdida o sin pérdida, transparencia y metadatos ICC/EXIF. |
| JPEG / JPG | `JPEngine` | Calidad configurable, submuestreo cromático, modo progresivo y composición de transparencia sobre un fondo. |
| PNG | `PngEngine` | Compresión sin pérdida y conservación de transparencia cuando corresponde. |
| AVIF | `AVIFEngine` | Disponible cuando la instalación de Pillow registra soporte AVIF. |

La disponibilidad de AVIF depende del soporte del códec en la instalación de Pillow. El gestor de motores registra este formato únicamente cuando detecta que está disponible.

---

## Perfiles disponibles

IMAGE OPTIMIZER incluye cuatro perfiles:

| Perfil | Descripción | Variantes | Valores de referencia |
|---|---|---|---|
| `gallery-main` | Imágenes principales de galerías | Escritorio + móvil | Configuración independiente por variante. |
| `gallery-extra` | Imágenes adicionales y lightboxes | 1 | Máx. 900 × 1350 px, calidad 80, método 6. |
| `profile` | Fotografías de perfil | Escritorio + móvil | Configuración independiente por variante. |
| `custom` | Dimensiones y calidad definidas por el usuario | 1 | Parámetros indicados por el usuario. |

Los perfiles `gallery-main` y `profile` generan dos variantes por imagen. Los sufijos predeterminados permiten distinguir las salidas de escritorio y móvil.

Los perfiles `gallery-extra` y `custom` generan una variante por imagen.

### Perfil gallery-main

Pensado para imágenes principales de galerías. Permite definir por separado dimensiones máximas, calidad, método y sufijo para escritorio y móvil.

### Perfil gallery-extra

Pensado para imágenes adicionales y lightboxes. Sus valores iniciales son:

- Ancho máximo: 900 px.
- Alto máximo: 1350 px.
- Calidad: 80.
- Método: 6.

### Perfil profile

Pensado para fotografías de perfil. Permite configurar variantes de escritorio y móvil de forma independiente.

### Perfil custom

Permite definir dimensiones máximas, calidad y método de compresión sin depender de una configuración de variante predefinida.

---

## Uso de la interfaz gráfica (GUI)

La GUI combina una interfaz web HTML/CSS/JavaScript con el motor de procesamiento Python mediante **PySide6**, **Qt WebEngine** y **QWebChannel**.

### Iniciar la GUI

Desde la carpeta raíz del proyecto:

```powershell
python gui_main.py
```

### Flujo de uso

1. **Añadir imágenes:** arrastra archivos a la cola o utiliza la opción para añadir una carpeta.
2. **Seleccionar formato:** elige el formato de salida disponible en la interfaz.
3. **Seleccionar perfil:** escoge `gallery-main`, `gallery-extra`, `profile` o `custom`.
4. **Configurar calidad:** ajusta el control global de calidad. Para el perfil personalizado también puedes establecer ancho, alto y calidad.
5. **Configurar metadatos:** define si se conservan los perfiles ICC y los metadatos EXIF, y si se corrige la orientación EXIF.
6. **Vista previa:** selecciona una imagen y genera una comparación entre el original y una muestra optimizada.
7. **Seleccionar destino:** indica la carpeta donde se guardarán los resultados.
8. **Iniciar optimización:** ejecuta el procesamiento y consulta el avance en tiempo real.
9. **Cancelar:** detén el lote de forma cooperativa; el procesador no interrumpe una escritura activa.
10. **Consultar resultados:** revisa los archivos optimizados, omitidos, con errores o cancelados, además del ahorro obtenido.
11. **Abrir resultados:** utiliza las opciones de la interfaz para abrir la carpeta de salida y consultar el informe CSV.

La vista previa es orientativa: utiliza una muestra de hasta 900 px por lado y no sustituye el procesamiento definitivo del lote.

---

## Uso de la CLI

La interfaz de línea de comandos permite ejecutar optimizaciones sin abrir la GUI.

### Listar perfiles

```powershell
python main.py --list-profiles
```

Forma corta:

```powershell
python main.py -l
```

### Listar formatos disponibles

```powershell
python main.py --list-formats
```

### Optimizar una carpeta con gallery-extra

```powershell
python main.py -i "C:\Fotos\Entrada" -o "C:\Fotos\Salida" -p gallery-extra
```

### Optimizar con gallery-main

```powershell
python main.py -i "C:\Fotos\Entrada" -o "C:\Fotos\Salida" -p gallery-main
```

### Seleccionar el formato de salida

```powershell
python main.py -i "C:\Fotos\Entrada" -o "C:\Fotos\Salida" -p gallery-extra --format jpeg
```

Los formatos indicados por la CLI incluyen `webp`, `jpeg` y `png`. AVIF se ofrece cuando el motor está disponible en la instalación.

### Perfil personalizado

```powershell
python main.py -i "C:\Fotos\Entrada" -o "C:\Fotos\Salida" -p custom --ancho 1200 --alto 1200 --calidad 85 --metodo 6
```

### Argumentos disponibles

| Argumento | Descripción |
|---|---|
| `-i`, `--input` | Carpeta de entrada con imágenes. |
| `-o`, `--output` | Carpeta donde se guardarán las imágenes optimizadas y el CSV. |
| `-p`, `--profile` | Perfil de optimización. |
| `--format` | Formato de salida. Predeterminado: `webp`. |
| `-l`, `--list-profiles` | Lista los perfiles disponibles y termina. |
| `-f`, `--list-formats` | Lista los formatos de salida disponibles y termina. |
| `--ancho` | Ancho máximo para el perfil `custom`. |
| `--alto` | Alto máximo para el perfil `custom`. |
| `--calidad` | Calidad para el perfil `custom` (0–100). |
| `--metodo` | Método de compresión (0–6). |
| `--config` | Ruta alternativa al archivo `config.json`. |

La CLI requiere entrada, salida y perfil para ejecutar un lote. Los argumentos de listado no requieren carpetas de entrada ni salida.

---

## Configuración

La aplicación utiliza `config.json` para definir extensiones de entrada, valores predeterminados, perfiles y políticas de optimización.

Entre las opciones que consume el proyecto se encuentran:

- `default_quality`: calidad predeterminada.
- `default_method`: método de compresión predeterminado.
- `input_extensions`: extensiones de entrada admitidas.
- `output_extension`: extensión de salida configurada.
- `metadata`: políticas de conservación de ICC y EXIF y corrección de orientación.
- `protections`: políticas de protección de calidad.
- `jpeg`: opciones específicas del motor JPEG.
- `profiles`: parámetros de cada perfil.

Las protecciones de procesamiento contemplan:

- `prefer_original_if_heavier`: evita conservar una salida más pesada que el original.
- `skip_if_already_optimized`: permite omitir imágenes que ya cumplen los límites del perfil.
- `min_savings_percent`: umbral mínimo de ahorro.

### Ubicación de la configuración

La ruta se resuelve según el modo de ejecución:

- **Desarrollo:** `config.json` en la carpeta raíz del proyecto.
- **Portable:** `config.json` junto al ejecutable.
- **Instalado:** `%APPDATA%\IMAGE OPTIMIZER\config.json`.

La modalidad instalada se identifica mediante el marcador `IMAGE_OPTIMIZER_INSTALLED` junto al ejecutable. En ese modo, la configuración predeterminada se copia a `%APPDATA%` únicamente si todavía no existe una configuración de usuario; las actualizaciones no sobrescriben ese archivo.

Se puede indicar una ruta explícita desde la CLI mediante `--config`.

---

## Resultados e informes

Al finalizar un lote, IMAGE OPTIMIZER genera:

```text
reporte_optimizacion.csv
```

El informe se guarda en la carpeta de salida seleccionada.

Incluye información por imagen y variante, entre ella:

- Nombre y ruta del archivo de entrada.
- Dimensiones originales y finales.
- Peso original y final.
- Ahorro en bytes y porcentaje de reducción.
- Perfil y variante utilizados.
- Estado de validación.
- Estado del procesamiento.
- Motivo de omisión o mensaje de error.
- Estado funcional del resultado.
- Intentos de compresión.
- Calidad final y método de compresión.
- Tiempo de procesamiento.

La GUI también presenta un resumen del lote con cantidades de imágenes optimizadas, omitidas, con errores y canceladas, además de los pesos y porcentajes de ahorro. Mantiene estadísticas acumuladas durante la sesión.

---

## Protecciones y comportamiento ante errores

El procesador incorpora mecanismos para evitar resultados no deseados:

- **No sobrescritura:** si un archivo de salida ya existe, se genera un nombre alternativo con sufijos `_1`, `_2`, etc.
- **Originales intactos:** los archivos de entrada no se modifican ni se eliminan.
- **Resultado más pesado:** puede omitirse una salida que supere el peso del original, según la configuración.
- **Imagen ya optimizada:** puede omitirse una imagen que ya cumple los límites del perfil y el formato de salida.
- **Ahorro mínimo:** puede aplicarse un umbral de ahorro porcentual.
- **Validación:** se comprueba que los archivos generados sean imágenes válidas del formato y dimensiones esperados.
- **Errores individuales:** un archivo corrupto o no válido no tiene por qué interrumpir el procesamiento de los demás archivos.
- **Cancelación cooperativa:** el lote se detiene entre archivos o variantes, sin interrumpir una escritura activa.

Si se producen errores parciales, el informe CSV conserva los resultados de las tareas procesadas y la CLI devuelve un código distinto de cero.

---

## Códigos de salida

| Código | Significado |
|---|---|
| `0` | Ejecución completada sin errores de procesamiento. |
| `1` | Error de configuración, argumentos o rutas inválidas, perfil/formato no disponible, errores de procesamiento o cancelación del lote. |

---

## Arquitectura modular

IMAGE OPTIMIZER utiliza una arquitectura por capas que mantiene el núcleo de procesamiento independiente de las interfaces y de la generación de informes.

### Estructura del proyecto

```text
IMAGE OPTIMIZER/
│
├── main.py                         # Punto de entrada de la CLI
├── gui_main.py                     # Punto de entrada de la GUI
├── image_optimizer.spec             # Configuración de PyInstaller
├── build_exe.bat                    # Automatización de compilación
├── requirements.txt                 # Dependencias de Python
├── config.json                      # Configuración de la aplicación
├── README.md
├── .gitignore
│
├── Assets/                          # Iconos y recursos de identidad visual
│
├── images/                          # Preview, screenshot y recursos gráficos
│
├── image_optimizer/
│   ├── core/                        # Carga, metadatos, validación y procesador
│   ├── engines/                     # Motores WebP, JPEG, PNG y AVIF
│   ├── profiles/                    # Perfiles y gestor de perfiles
│   ├── io/                          # Escaneo de entrada y gestión de salidas
│   ├── reports/                     # Generación de informes CSV
│   ├── services/                    # Orquestación de la aplicación
│   ├── gui/                         # Ventana, worker y puente Qt/Python
│   │   └── web/                     # HTML, CSS y JavaScript de la GUI
│   └── utils/                       # Configuración, logging y utilidades
│
├── tests/                           # Pruebas automatizadas
├── tools/
│   └── benchmark_scalability.py     # Benchmark de escalabilidad
└── docs/                            # Documentación técnica y resultados
```

### `core/`

Contiene el núcleo de procesamiento:

- `image_loader.py`: carga imágenes y extrae metadatos.
- `image_metadata.py`: estructura de metadatos de imagen.
- `image_validator.py`: valida archivos de salida.
- `processor.py`: coordina carga, motor, validación, protecciones y cancelación.

El procesador no depende de la GUI ni del generador de informes.

### `engines/`

Contiene los motores de codificación:

- `base.py`: contrato común de los motores.
- `engine_manager.py`: registro y selección del motor por formato.
- `webp_engine.py`: salida WebP.
- `jpeg_engine.py`: salida JPEG/JPG.
- `png_engine.py`: salida PNG.
- `avif_engine.py`: salida AVIF cuando el códec está disponible.

### `profiles/`

Define los parámetros de optimización mediante perfiles y variantes:

- `profile.py`: clases base `Profile` y `Variant`.
- `profile_manager.py`: registro e instancia de perfiles.
- `gallery_main.py`: perfil de galería principal.
- `gallery_extra.py`: perfil de imágenes adicionales.
- `profile_photo.py`: perfil de fotografías de perfil.
- `custom.py`: perfil personalizado.

### `io/`

Gestiona el escaneo de carpetas, la validación de extensiones y la creación de rutas de salida sin sobrescribir archivos existentes.

### `reports/`

Genera el informe CSV detallado y el resumen del lote.

### `services/`

Contiene `application_service.py`, que coordina el procesamiento y ofrece una API común para la CLI y la GUI.

### `gui/`

Contiene la ventana principal, el worker de procesamiento y el puente `QWebChannel` que conecta JavaScript con Python.

La interfaz web se organiza en:

- `index.html`: estructura de la interfaz.
- `styles.css`: presentación visual.
- `app.js`: interacción y comunicación con el puente.

El procesamiento se ejecuta en un hilo de trabajo para mantener la interfaz receptiva.

### `utils/`

Incluye la resolución y lectura de configuración, logging, gestión de nombres y rutas y cálculos de tamaños y porcentajes.

---

## Flujo de procesamiento

La arquitectura mantiene el flujo principal separado de las interfaces:

```text
             GUI (PySide6) ─────┐
                                │
             CLI (main.py) ─────┤
                                ▼
                       ApplicationService
                                │
                                ▼
                         ProfileManager
                                │
                                ▼
                            Processor
                                │
                                ▼
                          ImageEngine
                                │
                                ▼
                    Archivo de imagen validado
                                │
                                ▼
                       Resultados del lote
                                │
                                ▼
                       Reporte CSV + resumen
```

Esta separación permite utilizar el mismo servicio de aplicación desde la CLI y la GUI, incorporar motores o perfiles y mantener desacopladas las responsabilidades.

---

## Benchmark y pruebas

### Benchmark de escalabilidad

El proyecto incluye:

```text
tools/benchmark_scalability.py
```

La herramienta permite ejecutar pruebas reproducibles con conjuntos de imágenes, lanzar la CLI en procesos separados, medir el pico de Working Set del proceso en Windows y validar los resultados mediante el CSV generado.

Ejemplo:

```powershell
python tools/benchmark_scalability.py --input "D:\Fotos_Benchmark" --work-dir "D:\Benchmark_IMAGE_OPTIMIZER_v12"
```

El benchmark utiliza hard links cuando es posible y recurre a copias si no lo es. No modifica los archivos originales.

Las métricas de memoria del proceso requieren Windows. Los tiempos dependen del equipo, el almacenamiento, los formatos, las dimensiones y el contenido de las imágenes; las comparaciones deben realizarse bajo condiciones equivalentes.

### Pruebas automatizadas

Instala pytest y ejecuta:

```powershell
pip install pytest
pytest
```

La suite incluye pruebas de:

- CLI y listado de perfiles.
- Configuración y resolución de rutas.
- Perfiles y variantes.
- Motores de salida.
- Procesamiento y validación.
- Gestión de archivos y rutas.
- Metadatos ICC y EXIF.
- Protecciones de calidad.
- Cancelación.
- Estados y generación de CSV.
- Gestión de memoria.
- Selección de archivos desde la GUI.
- Escalabilidad.

---

## Requisitos

- Windows para la aplicación de escritorio y la compilación del ejecutable.
- Python 3.10 o superior.
- Pillow 12.3.0 o superior.
- PySide6 6.4.0 o superior.
- PyInstaller para generar el ejecutable.
- pytest para ejecutar las pruebas.

Las dependencias principales se encuentran en `requirements.txt`.

---

## Instalación y ejecución en desarrollo

Desde la carpeta raíz del proyecto:

```powershell
# Crear un entorno virtual
python -m venv .venv

# Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

Para iniciar la interfaz gráfica:

```powershell
python gui_main.py
```

Para utilizar la CLI:

```powershell
python main.py --list-profiles
```

Para ejecutar las pruebas:

```powershell
pip install pytest
pytest
```

---

## Compilación del ejecutable

La aplicación puede empaquetarse desde el código fuente como un ejecutable Windows mediante **PyInstaller** y el archivo `image_optimizer.spec`. Si solo quieres utilizar la aplicación, descarga el ZIP publicado en [GitHub Releases](https://github.com/Pablitus666/IMAGE-OPTIMIZER/releases/latest); no es necesario compilarla.

Instala la herramienta de compilación:

```powershell
pip install pyinstaller
```

Ejecuta la compilación desde la carpeta raíz:

```powershell
pyinstaller image_optimizer.spec --clean --noconfirm
```

También se incluye un script de automatización:

```powershell
.\build_exe.bat
```

El ejecutable generado se encuentra en:

```text
dist/IMAGE OPTIMIZER.exe
```

La configuración de PyInstaller incorpora la interfaz web, los recursos gráficos y los módulos de la aplicación. Si existe `config.json` en la raíz, se incorpora como recurso de la distribución.

### Modos de configuración

La aplicación distingue entre ejecución de desarrollo, portable e instalada. La versión portable utiliza el archivo `config.json` situado junto al ejecutable. La modalidad instalada utiliza `%APPDATA%\IMAGE OPTIMIZER\config.json` cuando detecta el marcador `IMAGE_OPTIMIZER_INSTALLED`.

---

## Descargar la aplicación para Windows

La versión compilada de **IMAGE OPTIMIZER** se distribuye como un archivo **ZIP** en la sección de Releases de GitHub. El ZIP contiene el ejecutable de la aplicación.

**[Descargar IMAGE OPTIMIZER desde GitHub Releases](https://github.com/Pablitus666/IMAGE-OPTIMIZER/releases/latest)**

1. Abre la página de Releases y descarga el archivo ZIP adjunto a la versión publicada.
2. Extrae el contenido del ZIP en una carpeta de tu equipo.
3. Ejecuta `IMAGE OPTIMIZER.exe`.

No necesitas instalar Python ni las dependencias de desarrollo para utilizar el ejecutable distribuido.

> **Nota sobre Windows:** el ejecutable está firmado con un certificado autofirmado. Aunque la firma puede verificarse, Windows SmartScreen podría mostrar una advertencia porque ese certificado no cuenta con la confianza automática de un certificado comercial.

---

## Notas importantes

- Los originales permanecen intactos.
- Las imágenes pequeñas no se amplían.
- La orientación EXIF puede corregirse antes de guardar la imagen.
- La conservación de ICC y EXIF se puede configurar.
- Los nombres existentes no se sobrescriben: se generan nombres alternativos.
- La vista previa utiliza una muestra limitada a 900 px por lado y su peso es orientativo.
- AVIF depende de la disponibilidad del códec en Pillow.
- Los archivos CSV se generan en la carpeta de salida, no en la raíz del repositorio.
- El archivo `config.json` debe mantenerse junto al proyecto o en la ubicación correspondiente al modo de ejecución.

---

## 📷 Capturas de pantalla

<p align="center">
  <img src="images/screenshot.png?v=2" alt="IMAGE OPTIMIZER screenshot" width="600"/>
</p>

---

## Seguridad e integridad de los archivos

IMAGE OPTIMIZER trabaja localmente con los archivos seleccionados por el usuario. Los originales no se modifican ni se eliminan durante la optimización.

Se recomienda revisar los archivos de entrada y salida y conservar copias de seguridad de los originales cuando se trate de material importante.

---

## Licencia

IMAGE OPTIMIZER is licensed under the **MIT License**.

Copyright (c) 2026 Walter Pablo Téllez Ayala

You are free to use, modify, and distribute this software in accordance with the terms of the MIT License.

See the [LICENSE](LICENSE) file for the full license text.

## 🤝 Contribuciones

Las contribuciones, sugerencias y mejoras son bienvenidas.

Si encuentras un problema o tienes una idea, puedes abrir un *issue* o *pull request*.

---

## 👨‍💻 Autor

**Walter Pablo Téllez Ayala**  
Software Developer  
📍 Bolivia 🇧🇴 <img src="https://flagcdn.com/w20/bo.png" width="20"/><br>
📧 pharmakoz@gmail.com

© 2026 — IMAGE OPTIMIZER

---

# IMAGE OPTIMIZER

**Optimización.**

**Conversión.**

**Rendimiento.**

**Todo desde una interfaz moderna o mediante CLI.**
