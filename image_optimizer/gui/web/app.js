/* IMAGE OPTIMIZER - Web interface logic */

class App {
    constructor() {
        this.bridge = null;
        this.files = []; // Lista de archivos en la cola
        this.profiles = [];
        this.formats = [];
        this.isProcessing = false;
        this.inputDir = "";
        this.outputDir = "";
        this.batchResult = null;
        this.selectedFileIndex = 0;
        this.processedFiles = new Set(); // Evita reprocesar archivos durante la sesión
        this.sessionResults = []; // Acumula resultados de todos los lotes de la sesión

        this.init();
    }

    async init() {
        await this.setupWebChannel();
        this.setupEventListeners();
    }

    async setupWebChannel() {
        return new Promise((resolve) => {
            new QWebChannel(qt.webChannelTransport, (channel) => {
                this.bridge = channel.objects.guiBridge;
                // Los slots Qt entregan el resultado mediante callbacks.
                this.bridge.listProfiles((profiles) => {
                    this.bridge.listFormats((formats) => {
                        this.initData(
                            Array.isArray(profiles) ? profiles : [],
                            Array.isArray(formats) ? formats : []
                        );
                        this.bridge.markAsReady();
                        resolve();
                    });
                });
            });
        });
    }

    initData(profiles, formats) {
        this.profiles = profiles;
        this.formats = formats;

        // Llenar select de perfiles
        const profileSelect = document.getElementById('profileSelect');
        profileSelect.innerHTML = '';
        profiles.forEach(([name, desc]) => {
            const option = document.createElement('option');
            option.value = name;
            option.textContent = `${name} — ${desc}`;
            profileSelect.appendChild(option);
        });

        // Llenar select de formatos
        const formatSelect = document.getElementById('outputFormat');
        formatSelect.innerHTML = '';

        formats.forEach(fmt => {
            const option = document.createElement('option');
            option.value = fmt;
            option.textContent = fmt.toUpperCase();
            formatSelect.appendChild(option);
        });

        // Formato predeterminado: WebP
        if (formats.includes('webp')) {
            formatSelect.value = 'webp';
        }

        this.updateProfileControls();
    }

    updateQualityControl() {
        const isPng = document.getElementById('outputFormat').value === 'png';
        const slider = document.getElementById('qualitySlider');
        slider.disabled = isPng;
        document.getElementById('qualityHelp').textContent = isPng
            ? 'PNG uses lossless compression; this control does not affect visual quality.'
            : 'This value applies to all profile variants.';
    }

    updateProfileControls() {
        const profileSelect = document.getElementById('profileSelect');
        const customControls = document.getElementById('customControls');

        if (profileSelect.value === 'custom') {
            customControls.classList.add('visible');
        } else {
            customControls.classList.remove('visible');
        }
    }

    setupEventListeners() {
        // Atajo Delete: limpia cola, vista previa y resultados (no durante procesamiento).
        document.addEventListener('keydown', (event) => {
            if (event.key !== 'Delete' || this.isProcessing) return;
            const target = event.target;
            if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return;
            event.preventDefault();
            this.resetBatch();
            this.showNotification('Queue and preview cleared. Session reset.', 'info');
        });

        // Drag & drop en la zona de la interfaz (feedback visual)
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');

        dropZone.addEventListener('click', () => fileInput.click());

        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('drag-over');
        });

        dropZone.addEventListener('drop', (e) => {
            // Qt captura los archivos del Explorador en DropAwareWebEngineView.
            // Evitar que Chromium intente abrir el archivo o navegue fuera de la app.
            e.preventDefault();
            dropZone.classList.remove('drag-over');
        });

        fileInput.addEventListener('change', (e) => {
            const files = Array.from(e.target.files);
            if (files.length > 0) {
                this.showNotification('Use “Select Input Folder” to add images from a folder.', 'info');
            }
            e.target.value = '';
        });

        // Seleccionar carpeta de entrada
        document.getElementById('btnAddFolder').addEventListener('click', () => {
            this.selectInputFolder();
        });

        // Cambiar perfil
        document.getElementById('profileSelect').addEventListener('change', () => {
            this.updateProfileControls();
        });

        const qualitySlider = document.getElementById('qualitySlider');
        qualitySlider.addEventListener('input', () => {
            document.getElementById('qualityValue').textContent = qualitySlider.value;
            const customQuality = document.getElementById('customQuality');
            if (customQuality) customQuality.value = qualitySlider.value;
        });
        document.getElementById('customQuality').addEventListener('input', (event) => {
            qualitySlider.value = Math.max(0, Math.min(100, Number(event.target.value || 80)));
            document.getElementById('qualityValue').textContent = qualitySlider.value;
        });
        document.getElementById('btnPreview').addEventListener('click', () => this.generatePreview());
        document.getElementById('outputFormat').addEventListener('change', () => this.updateQualityControl());
        this.updateQualityControl();

        // Seleccionar carpeta de salida
        document.getElementById('btnSelectOutput').addEventListener('click', () => {
            this.selectOutputFolder();
        });

        // Iniciar procesamiento
        document.getElementById('btnProcess').addEventListener('click', () => {
            this.startProcessing();
        });

        // Cancelar
        document.getElementById('btnCancel').addEventListener('click', () => {
            this.cancelProcessing();
        });

        // Nueva optimización
        document.getElementById('btnNewBatch').addEventListener('click', () => {
            this.resetBatch();
        });

        // Abrir carpeta de destino e informe CSV
        document.getElementById('btnOpenFolder').addEventListener('click', () => {
            this.openOutputFolder();
        });

        // Ventana About
        const aboutOverlay = document.getElementById('aboutOverlay');
        const openAbout = () => { aboutOverlay.style.display = 'flex'; };
        const closeAbout = () => { aboutOverlay.style.display = 'none'; };
        document.getElementById('btnAbout').addEventListener('click', openAbout);
        document.getElementById('btnAboutClose').addEventListener('click', closeAbout);
        aboutOverlay.addEventListener('click', (event) => {
            if (event.target === aboutOverlay) closeAbout();
        });
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && aboutOverlay.style.display !== 'none') closeAbout();
        });

        // Ajustes
        document.getElementById('btnSettings').addEventListener('click', () => {
            this.showNotification('Settings are configured in config.json.', 'info');
        });
    }

    selectInputFolder() {
        if (!this.bridge) {
            this.showNotification('The connection to Python is not ready yet.', 'error');
            return;
        }
        this.bridge.selectInputFolder((folder) => {
            if (!folder) return;
            this.inputDir = folder;
            this.bridge.scanInputFolder(folder, (images) => {
                this.files = Array.isArray(images) ? images : [];
                this.selectedFileIndex = 0;
                this.renderQueueList();
                this.updateQueueInfo();
                this.showNotification(
                    `Found ${this.files.length} images in the folder`,
                    'info'
                );
            });
        });
    }

    selectOutputFolder() {
        if (!this.bridge) {
            this.showNotification('The connection to Python is not ready yet.', 'error');
            return;
        }
        this.bridge.selectOutputFolder((folder) => {
            if (!folder) return;
            this.outputDir = folder;
            document.getElementById('outputPath').value = folder;
        });
    }

    setInputDirectory(folder) {
        this.inputDir = folder;
        this.showNotification(`Input folder: ${folder}`, 'info');
    }

    setOutputPath(folder) {
        this.outputDir = folder;
        document.getElementById('outputPath').value = folder;
    }

    renderQueueList() {
        const queueList = document.getElementById('queueList');
        queueList.innerHTML = '';
        this.files.forEach((file, index) => {
            const item = document.createElement('div');
            item.className = 'queue-item' + (index === this.selectedFileIndex ? ' selected' : '');
            item.addEventListener('click', (event) => {
                if (event.target.closest('.queue-item-remove')) return;
                this.selectedFileIndex = index;
                this.renderQueueList();
            });
            item.innerHTML = `
                <div class="queue-item-thumb">📷</div>
                <div class="queue-item-info">
                    <div class="queue-item-name">${file.name}</div>
                    <div class="queue-item-meta">${this.formatSize(file.size)} • ${file.type}</div>
                </div>
                <button class="queue-item-remove" onclick="app.removeFile(${index})">×</button>
            `;
            queueList.appendChild(item);
        });
    }

    removeFile(index) {
        this.files.splice(index, 1);
        this.selectedFileIndex = Math.min(this.selectedFileIndex, Math.max(0, this.files.length - 1));
        this.renderQueueList();
        this.updateQueueInfo();
    }

    updateQueueInfo() {
        const count = document.getElementById('queueCount');
        const size = document.getElementById('queueSize');
        const totalSize = this.files.reduce((sum, f) => sum + f.size, 0);
        count.textContent = `${this.files.length} images`;
        size.textContent = this.formatSize(totalSize);
    }

    formatSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    getProfileOverrides() {
        const quality = parseInt(document.getElementById('qualitySlider').value || '80', 10);
        const profileName = document.getElementById('profileSelect').value;
        if (profileName === 'custom') {
            return {
                max_width: document.getElementById('customWidth').value ? parseInt(document.getElementById('customWidth').value) : null,
                max_height: document.getElementById('customHeight').value ? parseInt(document.getElementById('customHeight').value) : null,
                quality,
                quality_override: quality,
                method: 6,
                suffix: ''
            };
        }
        return { quality_override: quality };
    }

    generatePreview() {
        if (!this.bridge || !this.files.length) {
            this.showNotification('Add images and select one to compare.', 'warning');
            return;
        }
        const file = this.files[this.selectedFileIndex] || this.files[0];
        const format = document.getElementById('outputFormat').value;
        const quality = parseInt(document.getElementById('qualitySlider').value || '80', 10);
        const profile = document.getElementById('profileSelect').value;
        const overrides = this.getProfileOverrides();
        const button = document.getElementById('btnPreview');
        button.disabled = true;
        button.textContent = 'Generating…';
        this.bridge.previewImage(file.path, format, quality, profile, overrides, (raw) => {
            button.disabled = false;
            button.textContent = 'Preview';
            let data;
            try { data = JSON.parse(raw); } catch (error) { data = { error: 'Could not parse the preview response.' }; }
            if (data.error) { this.showNotification('Preview: ' + this.translateErrorMessage(data.error), 'error'); return; }
            document.getElementById('previewOriginal').src = data.original;
            document.getElementById('previewOptimized').src = data.optimized;
            document.getElementById('previewFormat').textContent = data.format;
            document.getElementById('previewOriginalMeta').textContent = `${this.formatSize(data.original_size)} · original file`;
            document.getElementById('previewOptimizedMeta').textContent = `${this.formatSize(data.preview_size)} · sample`;
            document.getElementById('previewGrid').style.display = 'grid';
            document.getElementById('previewEmpty').style.display = 'none';
        });
    }

    getMetadataOptions() {
        return {
            preserve_icc: document.getElementById('preserveIcc').checked,
            preserve_exif: document.getElementById('preserveExif').checked,
            remove_orientation_after_transpose: document.getElementById('removeOrientation').checked,
        };
    }

    async startProcessing() {
        if (this.files.length === 0) {
            this.showNotification('Select an input folder containing images.', 'warning');
            return;
        }

        if (!this.outputDir) {
            this.showNotification('Select an output folder.', 'warning');
            return;
        }

        if (this.isProcessing) {
            this.showNotification('Processing is already in progress.', 'warning');
            return;
        }
        const pendingFiles = this.files.filter(file => !this.processedFiles.has(this.normalizeFilePath(file.path)));
        if (pendingFiles.length === 0) {
            this.showNotification('All files in this queue have already been processed. Press Delete to clear the queue or add new files.', 'info');
            return;
        }
        const profileName = document.getElementById('profileSelect').value;
        const outputFormat = document.getElementById('outputFormat').value;
        const profileOverrides = this.getProfileOverrides();
        const metadataOptions = this.getMetadataOptions();

        this.isProcessing = true;
        document.getElementById('btnProcess').style.display = 'none';
        document.getElementById('btnCancel').style.display = 'block';
        document.getElementById('resultsPanel').style.display = 'none';
        document.getElementById('statusMessage').textContent = 'Starting processing…';

        try {
            this.bridge.startProcessing(
                this.inputDir,
                this.outputDir,
                profileName,
                outputFormat,
                profileOverrides,
                metadataOptions,
                pendingFiles.map(file => file.path)
            );
        } catch (err) {
            console.error(err);
            this.showNotification('Error starting processing: ' + err.message, 'error');
            this.resetUI();
        }
    }

    cancelProcessing() {
        if (this.bridge) {
            this.bridge.requestCancel();
        }
        this.showNotification('Cancelling processing…', 'warning');
    }

    resetBatch() {
        if (this.isProcessing) {
            this.showNotification('The queue cannot be cleared while processing. Cancel the operation and wait for it to finish.', 'warning');
            return;
        }
        this.files = [];
        this.processedFiles.clear();
        this.inputDir = "";
        this.outputDir = "";
        const outputPathField = document.getElementById('outputPath');
        if (outputPathField) outputPathField.value = "";
        this.batchResult = null;
        this.sessionResults = [];
        this.selectedFileIndex = 0;
        this.updateSessionSummary();
        document.getElementById('queueList').innerHTML = '';
        document.getElementById('resultsPanel').style.display = 'none';
        document.getElementById('btnProcess').style.display = 'block';
        document.getElementById('btnCancel').style.display = 'none';
        document.getElementById('progressFill').style.width = '0%';
        document.getElementById('progressPercent').textContent = '0%';
        document.getElementById('statCompleted').textContent = '0';
        document.getElementById('statTotal').textContent = '0';
        document.getElementById('currentFile').textContent = 'No file selected';
        document.getElementById('statusMessage').textContent = '';
        this.clearPreview();
        this.updateQueueInfo();
    }

    clearPreview() {
        document.getElementById('previewOriginal').removeAttribute('src');
        document.getElementById('previewOptimized').removeAttribute('src');
        document.getElementById('previewFormat').textContent = '—';
        document.getElementById('previewOriginalMeta').textContent = '';
        document.getElementById('previewOptimizedMeta').textContent = '';
        document.getElementById('previewGrid').style.display = 'none';
        document.getElementById('previewEmpty').style.display = 'block';
    }

    normalizeFilePath(path) {
        return String(path || '').replace(/\\/g, '/').toLowerCase();
    }

    resetUI() {
        this.isProcessing = false;
        document.getElementById('btnProcess').style.display = 'block';
        document.getElementById('btnCancel').style.display = 'none';
    }

    // ===== Callbacks desde Python =====

    onProcessingStarted() {
        this.showNotification('Processing started', 'info');
    }

    onProgress(info) {
        const percent = info.total_files > 0 
            ? Math.round((info.completed_files / info.total_files) * 100) 
            : 0;

        document.getElementById('progressFill').style.width = percent + '%';
        document.getElementById('progressPercent').textContent = percent + '%';
        document.getElementById('statCompleted').textContent = info.completed_files;
        document.getElementById('statTotal').textContent = info.total_files;

        if (info.current_file) {
            const name = info.current_file.split('/').pop().split('\\').pop();
            document.getElementById('currentFile').textContent = name;
        }

        document.getElementById('statusMessage').textContent = 
            `Processing file ${info.completed_files} of ${info.total_files}`;
    }

    onProcessingFinished(batchResult) {
        // Marcar rutas de resultados como procesadas (también errores/omitidos), para evitar ciclos.
        if (batchResult && Array.isArray(batchResult.results)) {
            batchResult.results.forEach(result => {
                if (result && result.input_path) this.processedFiles.add(this.normalizeFilePath(result.input_path));
            });
        }
        this.batchResult = batchResult;
        // Acumular cada lote una sola vez en la sesión actual.
        if (batchResult && Array.isArray(batchResult.results)) {
            this.sessionResults.push(...batchResult.results);
        }
        this.updateSessionSummary();
        this.isProcessing = false;
        document.getElementById('btnProcess').style.display = 'block';
        document.getElementById('btnCancel').style.display = 'none';

        // Llenar estadísticas
        document.getElementById('resTotal').textContent = batchResult.total_files;
        document.getElementById('resOk').textContent = batchResult.success_count;
        document.getElementById('resSkipped').textContent = batchResult.skip_count;
        document.getElementById('resError').textContent = batchResult.error_count;
        document.getElementById('resCancelled').textContent = batchResult.cancelled_count;

        const originalTotal = batchResult.results.reduce((sum, r) => sum + r.original_size, 0);
        const finalTotal = batchResult.results.reduce((sum, r) => sum + r.final_size, 0);
        const savings = originalTotal - finalTotal;
        const reduction = originalTotal > 0 ? Math.round((savings / originalTotal) * 100) : 0;

        document.getElementById('resOriginalSize').textContent = this.formatSize(originalTotal);
        document.getElementById('resFinalSize').textContent = this.formatSize(finalTotal);
        document.getElementById('resSavings').textContent = this.formatSize(savings);
        document.getElementById('resReduction').textContent = reduction + '%';

        document.getElementById('resultsPanel').style.display = 'block';
        document.getElementById('statusMessage').textContent = 
            batchResult.cancelled 
                ? 'Processing cancelled' 
                : 'Processing completed';
    }

    updateSessionSummary() {
        const results = this.sessionResults || [];
        const count = (state) => results.filter(r => r.outcome_state === state).length;
        const optimized = results.filter(r => r.outcome_state === 'optimizado');
        const originalBytes = optimized.reduce((sum, r) => sum + Number(r.original_size || 0), 0);
        const finalBytes = optimized.reduce((sum, r) => sum + Number(r.final_size || 0), 0);
        const savedBytes = optimized.reduce((sum, r) => sum + Math.max(0, Number(r.savings_bytes || 0)), 0);
        const totalSeconds = results.reduce((sum, r) => sum + Math.max(0, Number(r.processing_time_seconds || 0)), 0);
        const totalAttempts = results.reduce((sum, r) => sum + Math.max(0, Number(r.compression_attempts || 0)), 0);
        const averageSeconds = results.length ? totalSeconds / results.length : 0;
        const filesPerMinute = totalSeconds > 0 ? (results.length / totalSeconds) * 60 : 0;
        const reduction = originalBytes > 0 ? (savedBytes / originalBytes) * 100 : 0;

        const values = {
            sessionTotal: results.length,
            sessionOptimized: count('optimizado'),
            sessionNoSavings: count('sin_ahorro'),
            sessionSkipped: count('omitido'),
            sessionErrors: count('error'),
            sessionCancelled: count('cancelado'),
            sessionOriginalSize: this.formatSize(originalBytes),
            sessionFinalSize: this.formatSize(finalBytes),
            sessionSavings: this.formatSize(savedBytes),
            sessionReduction: `${reduction.toFixed(2)}%`,
            sessionAttempts: totalAttempts,
            sessionTime: `${totalSeconds.toFixed(2)} s`,
            sessionAverageTime: `${averageSeconds.toFixed(2)} s`,
            sessionSpeed: `${filesPerMinute.toFixed(2)} files/min`,
        };
        Object.entries(values).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) element.textContent = value;
        });

        const bar = document.getElementById('sessionSavingsBar');
        if (bar) bar.style.width = `${Math.max(0, Math.min(100, reduction))}%`;
    }

    onProcessingError(message) {
        this.isProcessing = false;
        document.getElementById('btnProcess').style.display = 'block';
        document.getElementById('btnCancel').style.display = 'none';
        const englishMessage = this.translateErrorMessage(message);
        document.getElementById('statusMessage').textContent = 'Error: ' + englishMessage;
        this.showNotification('Error: ' + englishMessage, 'error');
    }

    onProcessingCancelled() {
        this.isProcessing = false;
        document.getElementById('btnProcess').style.display = 'block';
        document.getElementById('btnCancel').style.display = 'none';
        document.getElementById('statusMessage').textContent = 'Processing cancelled';
        this.showNotification('Processing cancelled', 'warning');
    }

    translateErrorMessage(message) {
        let text = String(message || 'An unknown error occurred.');
        const translations = [
            ['La carpeta de entrada no existe:', 'The input folder does not exist:'],
            ['La ruta de entrada no es una carpeta:', 'The input path is not a folder:'],
            ['El archivo no existe:', 'File does not exist:'],
            ['Extensión no soportada:', 'Unsupported extension:'],
            ['Soportadas:', 'Supported:'],
            ['No se pudo abrir la imagen', 'Could not open image'],
            ['Extensión inválida en la configuración:', 'Invalid extension in configuration:'],
            ['Configuración de extensiones inválida:', 'Invalid extension configuration:'],
            ['Formato de salida no soportado:', 'Unsupported output format:'],
            ['Disponibles:', 'Available:'],
            ['El archivo generado no pasó la validación', 'The generated file failed validation'],
            ['Perfil desconocido', 'Unknown profile'],
        ];
        for (const [source, target] of translations) {
            text = text.replaceAll(source, target);
        }
        return text;
    }

    showError(message) {
        this.showNotification(this.translateErrorMessage(message), 'error');
    }

    showNotification(message, type = 'info') {
        const notification = document.getElementById('notification');
        notification.textContent = message;
        notification.className = `notification show ${type}`;
        setTimeout(() => {
            notification.classList.remove('show');
        }, 4000);
    }

    openOutputFolder() {
        if (!this.bridge || !this.outputDir) {
            this.showNotification('No output folder has been selected.', 'warning');
            return;
        }
        this.bridge.openOutputFolder(this.outputDir, (error) => {
            if (error) this.showNotification(error, 'error');
            else this.showNotification('Opening output folder…', 'info');
        });
    }

    // Llamado desde Python tras escanear la carpeta o soltar archivos
    onFilesScanned(files) {
        this.files = files;
        this.selectedFileIndex = 0;
        this.renderQueueList();
        this.updateQueueInfo();
    }

    // Llamado desde Python cuando se sueltan archivos individualmente
    onFilesDropped(files) {
        // Añadir los nuevos archivos a la cola existente (evitar duplicados por nombre)
        const existingPaths = new Set(this.files.map(f => this.normalizeFilePath(f.path)));
        const newFiles = files.filter(f => !existingPaths.has(this.normalizeFilePath(f.path)) && !this.processedFiles.has(this.normalizeFilePath(f.path)));

        if (newFiles.length === 0) {
            this.showNotification('All files are already in the queue.', 'info');
            return;
        }

        this.files = [...this.files, ...newFiles];
        this.renderQueueList();
        this.updateQueueInfo();
        this.showNotification(`${newFiles.length} file(s) added to the queue`, 'info');
    }
}

// Inicializar la aplicación y exponer la instancia explícitamente en window.
// Python ejecuta callbacks mediante window.app y los botones usan app.*.
document.addEventListener('DOMContentLoaded', () => {
    window.app = new App();
});