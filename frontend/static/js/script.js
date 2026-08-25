document.addEventListener('DOMContentLoaded', () => {
    initializeTabs();
    initializeVisualization();
    initializeColumnCustomization();
    initializeVisualizationControls();

    // Aplicar traducciones al cargar la página
    if (typeof applyTranslations === 'function') {
        applyTranslations();
    }

    // IMPORTANTE: Cargar datos si estamos en la página de visualización
    if (document.getElementById('main-app')) {
        loadInitialVisualization();
    }
});

// Función para cargar visualización inicial
async function loadInitialVisualization() {
    try {
        console.log('Loading initial visualization...');

        // Verificar si hay datos cargados en el servidor
        const response = await fetch('/visualize');
        const result = await response.json();

        if (result.success) {
            currentVisualizationData = result;
            currentMode = result.mode;

            // ⭐ AQUÍ ESTÁ EL FIX - Usar total_generations en lugar de max_generation
            maxGeneration = result.total_generations || result.max_generation || 0;

            console.log('Data loaded:', result);
            console.log('Max generation set to:', maxGeneration); // ✅ Agregar este log

            // Actualizar el slider con el valor máximo correcto
            const range = document.getElementById("myRange");
            const span = document.getElementById("myValue");
            if (range && span) {
                range.max = maxGeneration;
                range.value = maxGeneration;
                span.textContent = maxGeneration;
            }

            // Renderizar gráfico principal
            plotAllGenerations(result);

            // Actualizar leyenda si existe
            updateLegend(result);

            // Mostrar/ocultar botón "3D Generation View" según el modo
            const toggle3dGenButton = document.getElementById('toggle3dGenButton');
            if (toggle3dGenButton) {
                if (currentMode === '2D') {
                    toggle3dGenButton.style.display = 'block';
                } else if (currentMode === '3D') {
                    toggle3dGenButton.style.display = 'none';
                }
            }

            // Mostrar/ocultar botón de rotación según el modo
            updateRotateButtonVisibility();

        } else {
            console.warn('No data available yet');
        }
    } catch (error) {
        console.error('Error loading initial visualization:', error);
    }
}

// Aplicación del estado
const appState = {
    activeTab: 'welcome',
};

function initializeTabs() {
    // Welcome tabs
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const targetTab = e.target.dataset.tab;
            switchWelcomeTab(targetTab);
        });
    });

    // Main app tabs
    const mainTabBtns = document.querySelectorAll('.main-tab-btn');
    mainTabBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const targetBtn = e.target.closest('[data-maintab]');
            if (targetBtn) switchMainTab(targetBtn.dataset.maintab);
        });
    });
}

function switchWelcomeTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.add('hidden'));

    const activeBtn = document.querySelector(`.tab-btn[data-tab="${tabName}"]`);
    const activePane = document.getElementById(`tab-${tabName}`);

    if (activeBtn) activeBtn.classList.add('active');
    if (activePane) activePane.classList.remove('hidden');
}

function switchMainTab(tabName) {
    console.log('Switching to tab:', tabName); // Debug

    // Remover clase active de todos los botones
    document.querySelectorAll('.main-tab-btn').forEach(btn => {
        btn.classList.remove('active');
        btn.classList.remove('bg-indigo-600', 'text-white');
        btn.classList.add('text-gray-300');
    });

    // Ocultar todos los paneles
    document.querySelectorAll('.main-tab-pane').forEach(pane => {
        pane.classList.add('hidden');
    });

    // Activar botón seleccionado
    const activeBtn = document.querySelector(`.main-tab-btn[data-maintab="${tabName}"]`);
    if (activeBtn) {
        activeBtn.classList.add('active', 'bg-indigo-600', 'text-white');
        activeBtn.classList.remove('text-gray-300');
        console.log('Button activated'); // Debug
    } else {
        console.error('Button not found for tab:', tabName); // Debug
    }

    // Mostrar panel seleccionado
    const activePane = document.getElementById(`main-${tabName}`);
    if (activePane) {
        activePane.classList.remove('hidden');
        console.log('Pane shown:', `main-${tabName}`); // Debug
    } else {
        console.error('Pane not found:', `main-${tabName}`); // Debug
    }

    // Cargar contenido específico si es necesario
    if (tabName === 'statistics' && appState.statsModule) {
        loadStatisticsTab();
    }
    // Manejar convergence-column al cambiar tabs
    // (está fuera de los tab-panes, hay que controlarlo manualmente)
    const convergenceColumn = document.getElementById('convergence-column');
    if (convergenceColumn) {
        if (tabName === 'visualization' && showConvergence) {
            // Solo mostrar si el usuario la había activado
            convergenceColumn.classList.remove('hidden');
        } else {
            // En cualquier otro tab, siempre ocultarla
            convergenceColumn.classList.add('hidden');
        }
    }
}

// NUEVA FUNCIÓN: Inicializar controles de visualización
function initializeVisualizationControls() {
    // Reduction Method slider
    const reductionSlider = document.getElementById('reduction-method');
    const reductionLabel = document.getElementById('m-reduction');

    if (reductionSlider && reductionLabel) {
        const methods = ['none', 'pca', 'tsne', 'umap', 'kernelpca'];
        const methodLabels = ['None', 'PCA', 't-SNE', 'UMAP', 'KernelPCA'];

        let isProcessing = false;
        let lastProcessedValue = null;
        let processingTimeout = null; // ✅ NUEVO: Para cancelar llamadas pendientes

        // Actualizar label cuando cambia el slider
        reductionSlider.addEventListener('input', (e) => {
            const value = parseInt(e.target.value);
            reductionLabel.textContent = methodLabels[value];
        });

        // ✅ USAR 'change' CON DEBOUNCE
        reductionSlider.addEventListener('change', async (e) => {
            const value = parseInt(e.target.value);
            const method = methods[value];

            // ✅ CANCELAR cualquier llamada pendiente
            if (processingTimeout) {
                clearTimeout(processingTimeout);
                processingTimeout = null;
                console.log('⏰ Cancelled pending call');
            }


            if (isProcessing) {
                console.log('⏳ Already processing, ignoring duplicate...');
                return;
            }

            if (lastProcessedValue === value) {
                console.log('Same value, skipping...');
                return;
            }

            processingTimeout = setTimeout(async () => {
                console.log(`Processing method change: ${method}`);
                isProcessing = true;
                lastProcessedValue = value;

                try {
                    await handleReductionMethodChange(method);
                } catch (error) {
                    console.error('Error in change handler:', error);
                    lastProcessedValue = null;
                } finally {
                    isProcessing = false;
                    processingTimeout = null;
                }
            }, 500); // ✅ Esperar medio segundo
        });
    }

    // Color Palette selector
    const colorPaletteSelect = document.getElementById('color-palette');
    if (colorPaletteSelect) {
        colorPaletteSelect.addEventListener('change', handleColormapChange);
    }

    // Checkboxes
    const tableSelectionCheck = document.getElementById('table-selection');
    if (tableSelectionCheck) {
        tableSelectionCheck.addEventListener('change', handleTableSelection);
    }

    const enableHoverCheck = document.getElementById('enable-hover');
    if (enableHoverCheck) {
        enableHoverCheck.addEventListener('change', handleEnableHover);
    }

    const hideSymbolicCheck = document.getElementById('hide-symbolic');
    if (hideSymbolicCheck) {
        hideSymbolicCheck.addEventListener('change', handleHideSymbolic);
    }

    // Scale slider
    const scaleSlider = document.getElementById('scale-slider');
    if (scaleSlider) {
        scaleSlider.addEventListener('input', handleScaleChange);
    }

    // Reset button
    const resetBtn = document.getElementById('reset-btn');
    if (resetBtn) {
        resetBtn.addEventListener('click', resetToDefaults);
    }

    const exitBtn = document.getElementById('exit-btn');
    if (exitBtn) {
        exitBtn.addEventListener('click', () => {
            window.location.href = '/';
        });
    }

    // Toggle Animation button
    const toggleAnimationBtn = document.getElementById('toggle-animation');
    if (toggleAnimationBtn) {
        toggleAnimationBtn.addEventListener('click', handlePlayButton);
    }

}

// FUNCIONES DE MANEJO DE CONTROLES
function handleTableSelection(e) {
    tableSelectionMode = e.target.checked;
    console.log('Table selection mode:', tableSelectionMode);

    if (tableSelectionMode) {
        // Seleccionar solo special items por defecto
        selectedLegendItems.clear();

        // Buscar las generaciones que corresponden a special items
        if (currentVisualizationData && currentVisualizationData.generations) {
            const generations = currentVisualizationData.generations;

            for (const [genKey] of Object.entries(generations)) {
                // Seleccionar si contiene palabras clave
                if (/target|initial|random|best|gen\s*0/i.test(genKey)) {
                    selectedLegendItems.add(genKey);
                }
            }
        }

        updateLegend(currentVisualizationData);

        if (currentVisualizationData) {
            const range = document.getElementById("myRange");
            const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

            if (currentSliderValue >= maxGeneration) {
                plotAllGenerations(currentVisualizationData);
            } else {
                updateVisualizationToGeneration(currentSliderValue);
            }
        }
    } else {
        selectedLegendItems.clear();
        updateLegend(currentVisualizationData);

        if (currentVisualizationData) {
            const range = document.getElementById("myRange");
            const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

            if (currentSliderValue >= maxGeneration) {
                plotAllGenerations(currentVisualizationData);
            } else {
                updateVisualizationToGeneration(currentSliderValue);
            }
        }
    }
}

function handleEnableHover(e) {
    const isEnabled = e.target.checked;
    console.log('Enable hover:', isEnabled);

    // Re-renderizar el gráfico para aplicar los cambios
    if (currentVisualizationData) {
        const range = document.getElementById("myRange");
        const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

        if (currentSliderValue >= maxGeneration) {
            plotAllGenerations(currentVisualizationData);
        } else {
            updateVisualizationToGeneration(currentSliderValue);
        }
    }
}

function handleHideSymbolic(e) {
    const hideSymbolic = e.target.checked;
    console.log('Hide symbolic:', hideSymbolic);

    // Re-renderizar el gráfico para aplicar los cambios
    if (currentVisualizationData) {
        const range = document.getElementById("myRange");
        const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

        if (currentSliderValue >= maxGeneration) {
            plotAllGenerations(currentVisualizationData);
        } else {
            updateVisualizationToGeneration(currentSliderValue);
        }
    }
}

function handleScaleChange(e) {
    const value = e.target.value / 100; // Normalizar a 0-1
    markerScale = value * 2; // Escala de 0 a 2x (puedes ajustar este rango)
    console.log('Scale changed:', markerScale);

    // Re-renderizar el gráfico para aplicar los cambios
    if (currentVisualizationData) {
        const range = document.getElementById("myRange");
        const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

        if (currentSliderValue >= maxGeneration) {
            plotAllGenerations(currentVisualizationData);
        } else {
            updateVisualizationToGeneration(currentSliderValue);
        }
    }
}

async function resetToDefaults() {
    const reductionSlider = document.getElementById('reduction-method');
    const reductionLabel = document.getElementById('m-reduction');
    if (reductionSlider && reductionLabel) {
        reductionSlider.value = 0;
        reductionLabel.textContent = 'None';
    }

    const colorPalette = document.getElementById('color-palette');
    if (colorPalette) colorPalette.value = 'spectrum';

    const tableSelection = document.getElementById('table-selection');
    if (tableSelection) {
        tableSelection.checked = false;
        tableSelectionMode = false;
        selectedLegendItems.clear();
    }

    const enableHover = document.getElementById('enable-hover');
    if (enableHover) enableHover.checked = true;

    const hideSymbolic = document.getElementById('hide-symbolic');
    if (hideSymbolic) hideSymbolic.checked = false;

    const scaleSlider = document.getElementById('scale-slider');
    if (scaleSlider) {
        scaleSlider.value = 50;
        markerScale = 1.0;
    }

    console.log('🔄 Reset to defaults - will reconfigure columns');

    // Re-renderizar con configuración actual
    if (currentVisualizationData) {
        updateLegend(currentVisualizationData);

        const range = document.getElementById("myRange");
        const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

        if (currentSliderValue >= maxGeneration) {
            plotAllGenerations(currentVisualizationData);
        } else {
            updateVisualizationToGeneration(currentSliderValue);
        }
    }

    // ✅ PREGUNTAR si quiere reconfigurar columnas
    const response = await showCustomConfirmModal(
        "Settings have been reset to defaults.\n\nDo you want to reconfigure the CSV columns?",
        ['Yes, reconfigure columns', 'No, keep current config']
    );

    if (response === 'Yes, reconfigure columns') {
        console.log('📋 Opening column customization...');
        openCustomizationPopup();
    } else {
        showModal('success', 'Reset Complete', 'All visualization settings have been reset to default values.\n\nColumn configuration has been preserved.');
    }
}



// Variables globales
let currentVisualizationData = null;
let currentMode = null;
let maxGeneration = 0;
let isChangingReductionMethod = false;
let isPlaying = false;
let currentFrame = 0;
let animationInterval = null;
let showEvolution = false;
let showConvergence = false;
let show3DGenerationView = false; // Nueva variable para controlar la vista alternativa
let evolutionTrace = null;
let evolutionTraceIndex = -1; // Index of the evolution trace in plotDiv.data when added via addTraces (-1 = embedded in full render)
let markerScale = 1.0;

// Variables para rotación 3D
let isRotating = false;
let rotationAngle = 0;
let rotationAnimFrameId = null;
const ROTATION_RADIUS = 2.0;
const ROTATION_SPEED = 0.015; // radianes por frame
const ROTATION_Z = 1.2; // altura de la cámara
// Track the user's current zoom level and elevation so rotation
// can continue while the user zooms/tilts independently.
let userZoomLevel = ROTATION_RADIUS;
let userElevation = ROTATION_Z;
let isAutoRelayout = false; // true while we are calling Plotly.relayout ourselves
let isRotationPaused = false; // true while user is dragging in 3D (pause relayout, keep angle)

// Variables para la leyenda y selección
let tableSelectionMode = false;
let selectedLegendItems = new Set();
const specialItems = ['Target Value', 'Initial Population', 'Random Trees', 'Best Individuals'];

// ========== INICIALIZAR VISUALIZACIÓN ==========
function initializeVisualization() {
    const range = document.getElementById("myRange");
    const span = document.getElementById("myValue");

    // Verificar si el slider y el span existen antes de usarlos
    if (range && span) {
        range.addEventListener("input", () => {
            span.textContent = range.value;
            updateVisualizationToGeneration(parseInt(range.value));
        });
    }

    // Inicializar botones y selectores
    const playButton = document.getElementById('playButton');
    const showAllButton = document.getElementById('showAllButton');
    const evolutionButton = document.getElementById('evolutionButton');
    const convergenceButton = document.getElementById('convergenceButton');
    const reductionMethodSelect = document.getElementById('reductionMethodSelect');
    const colorBySelect = document.getElementById('colorBySelect');
    const modal = document.getElementById('modal');

    if (playButton) {
        playButton.addEventListener('click', handlePlayButton);
    }

    if (showAllButton) {
        showAllButton.addEventListener('click', handleShowAllButton);
    }

    if (evolutionButton) {
        // Determinar qué función usar según el modo
        if (currentMode === '2D') {
            evolutionButton.addEventListener('click', handleToggle3DGenerationView);
        } else {
            evolutionButton.addEventListener('click', handleEvolutionButton);
        }
    }

    if (convergenceButton) {
        convergenceButton.addEventListener('click', handleConvergenceButton);
    }

    // Inicializar botón de vista 3D con generación
    const toggle3dGenButton = document.getElementById('toggle3dGenButton');
    if (toggle3dGenButton) {
        toggle3dGenButton.addEventListener('click', handleToggle3DGenerationView);
    }

    // Inicializar botón de rotación 3D
    const rotateButton = document.getElementById('rotateButton');
    if (rotateButton) {
        rotateButton.addEventListener('click', handleRotateButton);
    }

    // Inicializar botón de interpretación con IA
    const interpretButton = document.getElementById('interpretButton');
    if (interpretButton) {
        interpretButton.addEventListener('click', handleInterpretButton);
    }

    if (reductionMethodSelect) {
        reductionMethodSelect.addEventListener('change', handleReductionMethodChange);
    }

    if (colorBySelect) {
        colorBySelect.addEventListener('change', handleColormapChange);
    }

    if (modal) {
        modal.addEventListener('click', function (e) {
            if (e.target === this) {
                closeModal();
            }
        });
    }

    // ========== UPLOAD AREA - CLICK Y DRAG & DROP ==========
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');

    if (uploadArea && fileInput) {
        // Click para abrir selector
        uploadArea.addEventListener('click', (e) => {
            // Solo abrir si NO es el input y NO es el label
            if (e.target.tagName !== 'INPUT' && e.target.tagName !== 'LABEL' && !e.target.closest('label')) {
                fileInput.click();
            }
        });

        // Drag enter
        uploadArea.addEventListener('dragenter', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('border-indigo-500', 'bg-indigo-500/10');
            uploadArea.classList.remove('border-indigo-500/30');
        });

        // Drag over
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('border-indigo-500', 'bg-indigo-500/10');
            uploadArea.classList.remove('border-indigo-500/30');
        });

        // Drag leave — only reset when actually leaving the uploadArea itself,
        // not when hovering over its children (img, p, label, etc.)
        uploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            e.stopPropagation();
            // relatedTarget is the element the cursor moved TO — if it's still
            // inside uploadArea we do nothing
            if (uploadArea.contains(e.relatedTarget)) return;
            uploadArea.classList.remove('border-indigo-500', 'bg-indigo-500/10');
            uploadArea.classList.add('border-indigo-500/30');
        });

        // Drop
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('border-indigo-500', 'bg-indigo-500/10');
            uploadArea.classList.add('border-indigo-500/30');

            const files = e.dataTransfer.files;
            if (files.length > 0) {
                // NOTE: fileInput.files is read-only, so we pass files directly
                handleFileSelect({ target: { files: files } });
            }
        });

        // Prevent the browser from opening the file if dropped outside uploadArea
        document.body.addEventListener('dragover', (e) => e.preventDefault());
        document.body.addEventListener('drop', (e) => e.preventDefault());
    }
}

// ========== SISTEMA DE PERSONALIZACIÓN DE COLUMNAS ==========

let colsActive = [0, 0, 0, 0, 0, 0, 0, 0]; // Todas DESACTIVADAS por defecto
let nameRows = [
    "IsBest",
    "Training",
    "Normalized Training",
    "Validation",
    "Normalized Validation",
    "Size",
    "Normalized Size",
    "Expression symbolic"
];

// Recuperar configuración guardada
const savedConfig = localStorage.getItem('colsActive');
const hasCustomized = localStorage.getItem('hasCustomized');

if (savedConfig && hasCustomized === 'true') {
    try {
        const parsed = JSON.parse(savedConfig);
        if (Array.isArray(parsed) && parsed.length === 8) {
            colsActive = parsed;
            console.log('✅ Loaded saved column configuration:', colsActive);
        }
    } catch (e) {
        console.error('❌ Error parsing saved config:', e);
        colsActive = [0, 0, 0, 0, 0, 0, 0, 0];
    }
} else {
    console.log('ℹ️ No saved configuration, all columns disabled by default');
}

// 🔥 SIEMPRE forzar que IsBest esté activa
if (colsActive[0] === 0) {
    console.log('🔥 Force-enabling IsBest (required for evolution trace)');
    colsActive[0] = 6;

    // Guardar inmediatamente
    localStorage.setItem('colsActive', JSON.stringify(colsActive));
}

// Modal de personalización
function initializeColumnCustomization() {
    const customizeBtn = document.querySelector('.w-full.bg-gradient-to-r');
    if (!customizeBtn) return;

    const overlay = createOverlay();
    const modal = createCustomizationModal();

    document.body.appendChild(overlay);
    document.body.appendChild(modal);

    customizeBtn.addEventListener('click', () => {
        openCustomizationPopup();
    });
}

function createOverlay() {
    const overlay = document.createElement('div');
    overlay.id = 'customization-overlay';
    overlay.className = 'fixed inset-0 bg-black/60 backdrop-blur-sm z-40 hidden';
    overlay.addEventListener('click', () => closeCustomizationPopup());
    return overlay;
}

function createCustomizationModal() {
    const modal = document.createElement('div');
    modal.id = 'customization-popup';
    modal.className = 'fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-gradient-to-br from-gray-900 to-gray-800 rounded-2xl shadow-2xl z-50 hidden w-[90%] max-w-2xl';

    modal.innerHTML = `
        <style>
            #customization-table-container::-webkit-scrollbar {
                width: 12px;
            }
            #customization-table-container::-webkit-scrollbar-track {
                background: rgba(55, 65, 81, 0.5);
                border-radius: 10px;
            }
            #customization-table-container::-webkit-scrollbar-thumb {
                background: linear-gradient(180deg, #6366f1 0%, #8b5cf6 100%);
                border-radius: 10px;
                border: 2px solid rgba(55, 65, 81, 0.5);
            }
            #customization-table-container::-webkit-scrollbar-thumb:hover {
                background: linear-gradient(180deg, #4f46e5 0%, #7c3aed 100%);
            }
        </style>
        <div class="flex flex-col max-h-[85vh]">
            <!-- Header -->
            <div class="bg-gradient-to-r from-indigo-600 to-purple-600 px-6 py-4 flex justify-between items-center rounded-t-2xl">
                <h2 class="text-2xl font-bold text-white">Edit columns from CSV file</h2>
                <p class="text-sm text-indigo-100 mt-1">Visualization mode (2D/3D) is determined by CSV structure</p>                
                <button id="close-customization" class="text-white hover:text-gray-200 transition-colors">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                </button>
            </div>
            
            <!-- Table Section with Scrollbar -->
            <div id="customization-table-container" class="flex-1 overflow-y-auto px-6 py-6" style="max-height: 500px;">
                <table class="w-full text-white">
                    <thead class="top-0 bg-gray-800 z-10">
                        <tr class="border-b-2 border-gray-600">
                            <th class="text-left py-4 px-4 font-semibold text-lg">Data</th>
                            <th class="text-center py-4 px-4 font-semibold text-lg">CSV column</th>
                        </tr>
                    </thead>
                    <tbody id="customization-table-body">
                        <!-- Filas generadas dinámicamente -->
                    </tbody>
                </table>
            </div>
            
            <!-- Footer Buttons -->
            <div class="px-6 py-4 bg-gray-800/50 border-t border-gray-700 flex gap-4 rounded-b-2xl">
                <button id="toggle-all-columns" class="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-semibold py-3 px-6 rounded-xl transition-all duration-300">
                    Toggle All
                </button>
                <button id="confirm-columns" class="flex-1 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white font-semibold py-3 px-6 rounded-xl transition-all duration-300 shadow-lg shadow-indigo-500/40">
                    Confirm
                </button>
            </div>
        </div>
    `;

    return modal;
}

function openCustomizationPopup() {
    const overlay = document.getElementById('customization-overlay');
    const popup = document.getElementById('customization-popup');

    console.log('\n🔧 Opening customization popup...');
    console.log('   Current colsActive:', colsActive);
    console.log('   Pending file:', pendingFile ? pendingFile.name : 'None');

    // ✅ Verificar si tiene configuración previa
    const savedConfig = localStorage.getItem('hasCustomized');
    const hasAnyActive = colsActive.some(val => val !== 0);

    console.log('   Has customized before (localStorage):', savedConfig === 'true');
    console.log('   Has active columns:', hasAnyActive);

    // ❌ NO activar todas por defecto aquí
    // Solo generar tabla con el estado actual
    generateCustomizationTable();

    // Determinar estado de Toggle All
    const allActive = colsActive.every(val => val !== 0);
    const allInactive = colsActive.every(val => val === 0);

    if (allInactive) {
        toggleAllState = true; // Próximo clic activará
    } else if (allActive) {
        toggleAllState = false; // Próximo clic desactivará
    } else {
        toggleAllState = true; // Estado mixto → activar todas
    }

    // Mostrar modal
    overlay.classList.remove('hidden');
    popup.classList.remove('hidden');

    console.log('   ✅ Modal opened');
    console.log('   Toggle All state:', toggleAllState ? 'WILL ACTIVATE' : 'WILL DEACTIVATE');

    // Event listeners
    document.getElementById('close-customization').addEventListener('click', closeCustomizationPopup);
    document.getElementById('confirm-columns').addEventListener('click', confirmColumnSelection);
    document.getElementById('toggle-all-columns').addEventListener('click', toggleAllColumns);
}

function loadSavedColumnConfiguration() {
    const savedConfig = localStorage.getItem('colsActive');
    const hasCustomized = localStorage.getItem('hasCustomized');

    if (savedConfig && hasCustomized === 'true') {
        try {
            const parsed = JSON.parse(savedConfig);

            if (Array.isArray(parsed) && parsed.length === 8) {
                colsActive = parsed;
                console.log('✅ Loaded saved column configuration:', colsActive);

                // 🔥 SIEMPRE forzar IsBest activa
                if (colsActive[0] === 0) {
                    console.log('🔥 Force-enabling IsBest after load');
                    colsActive[0] = 6;
                    localStorage.setItem('colsActive', JSON.stringify(colsActive));
                }

                return true;
            }
        } catch (e) {
            console.error('❌ Error parsing saved config:', e);
        }
    }

    console.log('ℹ️ No saved configuration, using empty state');
    colsActive = [6, 0, 0, 0, 0, 0, 0, 0]; // 🔥 IsBest activa por defecto
    return false;
}

document.addEventListener('DOMContentLoaded', () => {
    // Cargar configuración guardada
    loadSavedColumnConfiguration();

    // ... resto de inicializaciones
    initializeTabs();
    initializeVisualization();
    initializeColumnCustomization();
    initializeVisualizationControls();

    if (document.getElementById('main-app')) {
        loadInitialVisualization();
    }
});

function closeCustomizationPopup() {
    const overlay = document.getElementById('customization-overlay');
    const popup = document.getElementById('customization-popup');

    overlay.classList.add('hidden');
    popup.classList.add('hidden');
}

function toggleColumnState(element) {
    const row = element.dataset.row;
    const td2 = document.getElementById(`cell-${row}`);
    const index = row - 6;

    // 🔥 BLOQUEAR toggle de IsBest
    if (index === 0) {
        console.log(`⚠️ Cannot toggle IsBest (required column)`);
        return;
    }

    console.log(`🔄 Toggle column ${row} (index ${index}), current value: ${colsActive[index]}`);

    if (colsActive[index] === 0) {
        // ✅ ACTIVAR: Asignar un valor temporal (se renumerará después)
        colsActive[index] = 999;  // Valor temporal para marcar como activa

        element.classList.remove('opacity-40', 'text-gray-400');
        element.classList.add('font-semibold', 'text-white');

        td2.innerHTML = '<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">?</span>';

        console.log(`   ✅ Activated (temp value: 999)`);
    } else {
        // ✅ DESACTIVAR
        colsActive[index] = 0;

        element.classList.add('opacity-40', 'text-gray-400');
        element.classList.remove('font-semibold', 'text-white');

        td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';

        console.log(`   ❌ Deactivated`);
    }

    // Renumerar todas las columnas activas
    renumberColumns();
}

function renumberColumns() {
    let count = 6;  // Las columnas opcionales empiezan en el índice 6

    console.log('🔢 Renumbering columns...');

    for (let i = 6; i <= 13; i++) {
        const td = document.querySelector(`td[data-row="${i}"]`);
        const td2 = document.getElementById(`cell-${i}`);
        const index = i - 6;

        if (colsActive[index] !== 0) {
            // Columna activa → asignar número correlativo
            colsActive[index] = count;

            if (td2) {
                td2.innerHTML = `<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">${count}</span>`;
            }

            console.log(`   Column ${i}: ACTIVE → position ${count}`);
            count++;
        } else {
            // Columna desactivada → mantener en 0
            if (td2) {
                td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
            }
            console.log(`   Column ${i}: DISABLED`);
        }
    }

    console.log("📋 Final colsActive:", colsActive);
}

let toggleAllState = false;  // false = todas desactivadas, true = todas activadas

function toggleAllColumns() {
    console.log(`\n🔄 Toggle All: ${toggleAllState ? 'ACTIVATING' : 'DEACTIVATING'} all columns`);

    if (toggleAllState) {
        // Activar todas
        for (let i = 6; i <= 13; i++) {
            const td = document.querySelector(`td[data-row="${i}"]`);
            const index = i - 6;

            colsActive[index] = 999;  // Valor temporal

            if (td) {
                td.classList.remove('opacity-40', 'text-gray-400');
                td.classList.add('font-semibold', 'text-white');
            }
        }

        renumberColumns();
        toggleAllState = false;  // Próximo clic desactivará

    } else {
        // Desactivar todas EXCEPTO IsBest
        for (let i = 6; i <= 13; i++) {
            const td = document.querySelector(`td[data-row="${i}"]`);
            const td2 = document.getElementById(`cell-${i}`);
            const index = i - 6;

            // 🔥 NO desactivar IsBest (índice 0)
            if (index === 0) {
                console.log(`   ⚠️ Skipping IsBest (required column)`);
                continue;
            }

            colsActive[index] = 0;

            if (td) {
                td.classList.add('opacity-40', 'text-gray-400');
                td.classList.remove('font-semibold', 'text-white');
            }

            if (td2) {
                td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
            }
        }

        console.log("   ❌ All columns deactivated (except IsBest)");
        toggleAllState = true;  // Próximo clic activará
    }

    console.log("📋 Final colsActive:", colsActive);
}

async function confirmColumnSelection() {
    console.log("\n✅ CONFIRMING COLUMN SELECTION");
    console.log("   Current colsActive:", JSON.stringify(colsActive));

    const activeCount = colsActive.filter(c => c !== 0).length;
    console.log(`   Active columns: ${activeCount}/8`);

    // Validar que al menos una columna esté activa
    if (activeCount === 0) {
        console.warn("⚠️ No columns selected!");
        showModal('warning', 'No Columns Selected',
            'You must select at least one optional column. Please select columns and try again.');
        return;
    }

    // ✅ Cerrar modal
    closeCustomizationPopup();

    // Guardar en localStorage
    localStorage.setItem('hasCustomized', 'true');
    localStorage.setItem('colsActive', JSON.stringify(colsActive));

    console.log("   ✅ Configuration saved to localStorage");
    debugColumnConfig();

    // ✅ PREGUNTAR si quiere recargar los datos con la nueva configuración
    const response = await showCustomConfirmModal(
        "Settings have been reset to defaults.\n\nDo you want to reconfigure which metadata columns to include?\n\n Note: This only affects optional data (IsBest, Training, Size, etc.)\nThe visualization mode (2D/3D) is determined by the CSV structure.",
        ['Yes, reconfigure columns', 'No, keep current config']
    );

    if (response === 'Yes, reload data') {
        console.log('\n🔄 User chose to reload data with new column config');

        // Verificar si hay un archivo cargado actualmente
        if (!currentVisualizationData) {
            showModal('info', 'No Data Loaded',
                'Column configuration saved.\n\nPlease upload a CSV file to see the changes.');
            return;
        }

        // ✅ Solicitar confirmación porque esto recargará todo
        const confirmReload = await showCustomConfirmModal(
            '⚠️ This will reload all data and reset any applied dimensionality reduction.\n\nAre you sure you want to continue?',
            ['Yes, reload', 'Cancel']
        );

        if (confirmReload === 'Yes, reload') {
            // Mostrar mensaje de carga
            showModal('info', 'Reloading Data', 'Reprocessing CSV with new column configuration...');

            // Esperar un momento para que se vea el modal
            await new Promise(resolve => setTimeout(resolve, 1000));

            // ✅ Recargar página para aplicar nueva configuración
            // (La configuración ya está en localStorage, se aplicará automáticamente)
            window.location.reload();
        } else {
            showModal('success', 'Reset Complete', 'All visualization settings have been reset to default values.\n\nMetadata column configuration has been preserved.');
        }

    } else {
        console.log('\n   ℹ️ User chose to keep current visualization');
        showModal('success', 'Configuration Saved',
            `Column configuration saved.\nActive columns: ${activeCount}\n\nChanges will apply on next file upload.`);
    }
}

function generateCustomizationTable() {
    const tbody = document.getElementById('customization-table-body');
    tbody.innerHTML = '';

    console.log('\n📋 Generating customization table...');
    console.log('   Current colsActive:', colsActive);

    for (let i = 6; i <= 13; i++) {
        const index = i - 6;
        const tr = document.createElement('tr');
        tr.className = 'border-b border-gray-700 hover:bg-gray-700/50 transition-colors';

        // Celda de nombre (clickeable)
        const td1 = document.createElement('td');

        // 🔥 Si es IsBest (índice 0), marcar como obligatoria
        if (index === 0) {
            td1.innerHTML = `${nameRows[index]} <span class="text-yellow-400 text-xs ml-1">(Required)</span>`;
        } else {
            td1.textContent = nameRows[index];
        }

        td1.className = 'py-4 px-4 cursor-pointer hover:text-indigo-400 transition-colors text-base';

        const isActive = colsActive[index] !== 0;

        // ✅ Estado visual según colsActive
        if (isActive) {
            td1.classList.add('font-semibold', 'text-white');
            console.log(`   Column ${i} (${nameRows[index]}): ACTIVE (value ${colsActive[index]})`);
        } else {
            td1.classList.add('opacity-40', 'text-gray-400');
            console.log(`   Column ${i} (${nameRows[index]}): DISABLED`);
        }

        td1.dataset.row = i;

        // 🔥 Solo permitir toggle si NO es IsBest
        if (index !== 0) {
            td1.addEventListener('click', function () {
                toggleColumnState(this);
            });
        } else {
            // IsBest no se puede desactivar
            td1.style.cursor = 'not-allowed';
            td1.title = 'This column is required for evolution trace';
            td1.classList.remove('hover:text-indigo-400');
        }

        // Celda de estado (número o ✖)
        const td2 = document.createElement('td');
        td2.className = 'text-center py-4 px-4';
        td2.dataset.index = i;
        td2.id = `cell-${i}`;

        if (isActive) {
            td2.innerHTML = `<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">${colsActive[index]}</span>`;
        } else {
            td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
        }

        tr.appendChild(td1);
        tr.appendChild(td2);
        tbody.appendChild(tr);
    }
}

function updateTable(colsActive) {
    console.log('\n🔄 Updating table visual state...');
    console.log('   colsActive:', colsActive);

    for (let i = 6; i <= 13; i++) {
        const index = i - 6;
        const td1 = document.querySelector(`td[data-row="${i}"]`);
        const td2 = document.getElementById(`cell-${i}`);

        if (!td1 || !td2) continue;

        const isActive = colsActive[index] !== 0;

        if (isActive) {
            // ✅ Activar visualmente
            td1.classList.remove('opacity-40', 'text-gray-400');
            td1.classList.add('font-semibold', 'text-white');
            td2.innerHTML = `<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">${colsActive[index]}</span>`;
        } else {
            // ❌ Desactivar visualmente
            td1.classList.add('opacity-40', 'text-gray-400');
            td1.classList.remove('font-semibold', 'text-white');
            td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
        }
    }
}

// ========== VALIDACIÓN AL SUBIR ARCHIVO ==========

async function validateColumnsBeforeUpload(file, totalColumns) {
    console.log('\n⚠️ VALIDATING COLUMNS...');
    console.log('   Total CSV columns:', totalColumns);
    console.log('   Current colsActive:', colsActive);

    // Validar columnas fuera de rango
    const outOfRange = colsActive.filter(i => i !== 0 && i >= totalColumns);

    if (outOfRange.length > 0) {
        console.log('   ❌ Columns out of range:', outOfRange);

        const response = await showCustomConfirmModal(
            `⚠️ Warning: The following active columns are outside the allowed range (0 - ${totalColumns - 1}): ${outOfRange.join(', ')}.\n\nClick "OK" to continue at your own risk (invalid columns will be skipped), or "Cancel" to abort.`,
            ['OK', 'Cancel']
        );

        if (response === 'OK') {
            // Desactivar columnas inválidas
            for (let i = 0; i < colsActive.length; i++) {
                if (colsActive[i] !== 0 && colsActive[i] >= totalColumns) {
                    console.log(`   Disabling column ${i + 6} (was ${colsActive[i]})`);
                    colsActive[i] = 0;
                }
            }
            updateTable(colsActive);
            return true;
        } else {
            return false;
        }
    }

    // Validar si hay columnas sin activar
    const activeColumns = colsActive.filter(i => i !== 0).length;
    const theoreticalColumns = totalColumns - 6; // Columnas opcionales en el CSV

    console.log(`   Active columns: ${activeColumns}`);
    console.log(`   Theoretical columns: ${theoreticalColumns}`);

    if (activeColumns < theoreticalColumns) {
        const response = await showCustomConfirmModal(
            "⚠️ Some columns are not activated. What do you want to do?",
            ['Activate all extra columns', 'Use only selected columns', 'Cancel']
        );

        if (response === 'Activate all extra columns') {
            console.log('   ✅ Activating all extra columns...');
            for (let i = 6; i < totalColumns; i++) {
                colsActive[i - 6] = i;
            }
            updateTable(colsActive);

            // Guardar configuración
            localStorage.setItem('hasCustomized', 'true');
            localStorage.setItem('colsActive', JSON.stringify(colsActive));

            return true;
        } else if (response === 'Use only selected columns') {
            console.log('   ✅ Using only selected columns');

            // 🔥 FORZAR que IsBest (índice 0) esté activa
            if (colsActive[0] === 0) {
                console.log('   ⚠️ IsBest was disabled, force-enabling for evolution trace...');
                colsActive[0] = 6; // Activar IsBest en columna 6
            }

            // ✅ Guardar configuración actual
            localStorage.setItem('hasCustomized', 'true');
            localStorage.setItem('colsActive', JSON.stringify(colsActive));

            console.log('   📋 Final colsActive with IsBest forced:', colsActive);

            return true;
        } else {
            console.log('   ❌ User cancelled');
            return false;
        }
    }

    console.log('   ✅ Validation passed');
    return true;
}

function showCustomConfirmModal(message, buttons) {
    return new Promise((resolve) => {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 z-50 flex items-center justify-center';
        modal.innerHTML = `
            <div class="fixed inset-0 bg-black/60 backdrop-blur-sm"></div>
            <div class="relative bg-gradient-to-br from-gray-900 to-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 p-6 border border-gray-700">
                <p class="text-white text-lg mb-6 whitespace-pre-line">${message}</p>
                <div class="flex gap-3">
                    ${buttons.map(btn => `
                        <button class="flex-1 px-4 py-2 rounded-lg font-semibold transition-all duration-300 ${btn === 'Cancel'
                ? 'bg-gray-700 hover:bg-gray-600 text-white'
                : 'bg-indigo-600 hover:bg-indigo-700 text-white'
            }" data-action="${btn}">
                            ${btn}
                        </button>
                    `).join('')}
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        modal.querySelectorAll('button').forEach(btn => {
            btn.addEventListener('click', () => {
                const action = btn.dataset.action;
                document.body.removeChild(modal);
                resolve(action);
            });
        });
    });
}

function showModal(type, title, message) {
    return new Promise((resolve) => {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 z-50 flex items-center justify-center';

        const iconColor = type === 'success' ? 'text-green-500' : 'text-red-500';
        const icon = type === 'success'
            ? '<svg class="w-16 h-16 mx-auto mb-4 ' + iconColor + '" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>'
            : '<svg class="w-16 h-16 mx-auto mb-4 ' + iconColor + '" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>';

        modal.innerHTML = `
            <div class="fixed inset-0 bg-black/60 backdrop-blur-sm" id="modal-backdrop"></div>
            <div class="relative bg-gradient-to-br from-gray-900 to-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 p-6 border border-gray-700">
                ${icon}
                <h3 class="text-2xl font-bold text-white text-center mb-2">${title}</h3>
                <p class="text-gray-300 text-center mb-6 whitespace-pre-line">${message}</p>
                <button class="w-full px-4 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-lg transition-all duration-300" id="modal-ok-btn">
                    OK
                </button>
            </div>
        `;

        document.body.appendChild(modal);

        const closeModal = () => {
            document.body.removeChild(modal);
            resolve();
        };

        document.getElementById('modal-ok-btn').addEventListener('click', closeModal);
        document.getElementById('modal-backdrop').addEventListener('click', closeModal);
    });
}

function closeModal() {
    const existingModals = document.querySelectorAll('.fixed.inset-0.z-50');
    existingModals.forEach(modal => {
        if (modal.parentNode) {
            modal.parentNode.removeChild(modal);
        }
    });
}

function updateLegend(vizData) {
    const legendContainer = document.getElementById('legend-container');
    if (!legendContainer) return;

    if (!vizData || !vizData.generations) return;

    const generations = vizData.generations;
    let html = '';

    // Solo mostrar GENERATIONS (sin special items duplicados)
    html += '<h4 class="text-xs font-bold text-indigo-400 mb-2 pb-1 border-b border-indigo-500/30 uppercase tracking-wider">Legend</h4>';

    const genEntries = Object.entries(generations).sort((a, b) => {
        return a[1].generation_number - b[1].generation_number;
    });

    genEntries.forEach(([genKey, genData]) => {
        const isSelected = tableSelectionMode ? selectedLegendItems.has(genKey) : true;
        const opacityClass = tableSelectionMode && !isSelected ? 'opacity-40' : '';
        const bgClass = tableSelectionMode && isSelected ? 'bg-indigo-500/20' : '';

        // Determinar símbolo según tipo
        let symbol = '●';
        let color = genData.color;

        if (/target/i.test(genKey)) {
            symbol = '✖';
            color = '#10b981';
        } else if (/initial|gen\s*0$/i.test(genKey)) {
            symbol = '▲';
            color = '#3b82f6';
        } else if (/random/i.test(genKey)) {
            symbol = '▼';
            color = '#a855f7';
        } else if (/best/i.test(genKey)) {
            symbol = '★';
            color = '#ef4444';
        }

        html += `
            <div class="flex items-center gap-2 p-1.5 rounded hover:bg-indigo-500/10 transition-colors ${tableSelectionMode ? 'cursor-pointer' : ''} ${bgClass} ${opacityClass}" 
                 data-legend-item="${genKey}">
                <div class="w-4 h-4 flex items-center justify-center flex-shrink-0 text-base" style="color: ${color};">
                    ${symbol}
                </div>
                <span class="text-xs text-gray-300 truncate" title="${genKey}">${genKey}</span>
            </div>
        `;
    });

    legendContainer.innerHTML = html;

    if (tableSelectionMode) {
        legendContainer.querySelectorAll('[data-legend-item]').forEach(item => {
            item.addEventListener('click', function () {
                const itemName = this.dataset.legendItem;
                handleLegendItemClick(itemName);
            });
        });
    }
}

function handleLegendItemClick(itemName) {
    if (!tableSelectionMode) return;

    if (selectedLegendItems.has(itemName)) {
        selectedLegendItems.delete(itemName);
    } else {
        selectedLegendItems.add(itemName);
    }

    updateLegend(currentVisualizationData);

    const range = document.getElementById("myRange");
    const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

    if (currentSliderValue >= maxGeneration) {
        plotAllGenerations(currentVisualizationData);
    } else {
        updateVisualizationToGeneration(currentSliderValue);
    }
}


// Variable global para almacenar el archivo temporalmente
let pendingFile = null;
let pendingTotalColumns = 0;

// ========== MANEJO DE ARCHIVO ==========
async function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file) return;

    if (file.size > 50 * 1024 * 1024) {
        showModal('error', 'File Too Large', 'File exceeds 50MB limit.');
        return;
    }

    if (!file.name.endsWith('.csv')) {
        showModal('error', 'Invalid Format', 'Please upload a CSV file.');
        return;
    }

    // Leer el archivo para contar columnas
    const text = await file.text();
    const firstLine = text.split('\n')[0];
    const totalColumns = firstLine.split(',').length;

    console.log(`\n${'='.repeat(60)}`);
    console.log(`FILE SELECTED: ${file.name}`);
    console.log(`${'='.repeat(60)}`);
    console.log(`   Total columns in CSV: ${totalColumns}`);

    // Guardar archivo y columnas para usar después
    pendingFile = file;
    pendingTotalColumns = totalColumns;

    // **VERIFICAR SI YA CONFIGURÓ COLUMNAS**
    const hasCustomized = localStorage.getItem('hasCustomized') === 'true';
    const hasActiveColumns = colsActive.some(col => col !== 0);

    console.log(`   Has customized before: ${hasCustomized}`);
    console.log(`   Current colsActive: ${JSON.stringify(colsActive)}`);
    console.log(`   Active columns count: ${colsActive.filter(c => c !== 0).length}/8`);

    if (!hasCustomized && !hasActiveColumns) {
        // NO HA CONFIGURADO NUNCA - Preguntar
        console.log(`\n   NO CONFIGURATION FOUND - Showing options modal`);

        const response = await showCustomConfirmModal(
            "You haven't customized the columns yet. What do you want to do?",
            ['Activate all columns', 'Customize now', 'Cancel']
        );

        if (response === 'Activate all columns') {
            console.log(`\n  USER CHOSE: Activate all columns`);

            // Activar todas las columnas automáticamente
            for (let i = 6; i < totalColumns; i++) {
                colsActive[i - 6] = i;
            }

            // Guardar configuración
            localStorage.setItem('hasCustomized', 'true');
            localStorage.setItem('colsActive', JSON.stringify(colsActive));

            console.log(`   Final colsActive: ${JSON.stringify(colsActive)}`);

            //Procesar archivo CON validación
            await processAndUploadFile(false); // ← false = validar

        } else if (response === 'Customize now') {
            console.log(`\nUSER CHOSE: Customize now - opening modal`);

            // Abrir el modal de customización
            openCustomizationPopup();
            return; // El proceso continuará en confirmColumnSelection

        } else {
            console.log(`\n    USER CANCELLED`);

            // Limpiar archivo pendiente
            pendingFile = null;
            pendingTotalColumns = 0;
            return;
        }

    } else {
        console.log(`\n CONFIGURATION EXISTS - Processing directly`);
        console.log(`   Active columns: ${JSON.stringify(colsActive)}`);

        await processAndUploadFile(false); // ← false = validar
    }

    console.log(`${'='.repeat(60)}\n`);
}


// Función mejorada para procesar y subir archivo
async function processAndUploadFile(skipValidation = true) {
    if (!pendingFile) {
        console.error(' No pending file to process');
        return;
    }

    const file = pendingFile;
    const totalColumns = pendingTotalColumns;

    console.log(`\n${'='.repeat(60)}`);
    console.log(` PROCESSING AND UPLOADING FILE`);
    console.log(`${'='.repeat(60)}`);
    console.log(`   File: ${file.name}`);
    console.log(`   Size: ${(file.size / 1024 / 1024).toFixed(2)} MB`);
    console.log(`   Total columns: ${totalColumns}`);
    console.log(`   Skip validation: ${skipValidation}`);

    // VALIDAR SOLO si skipValidation es false
    if (!skipValidation) {
        console.log(' Running validation...');
        const isValid = await validateColumnsBeforeUpload(file, totalColumns);

        if (!isValid) {
            console.log(`Validation failed - aborting upload`);
            pendingFile = null;
            pendingTotalColumns = 0;
            return;
        }
    } else {
        console.log(`Skipping validation (user already customized)`);
    }

    // Mostrar qué columnas se enviarán
    console.log('\nCOLUMN CONFIGURATION TO SEND:');
    console.log('   colsActive:', JSON.stringify(colsActive));
    console.log('   Active columns:', colsActive.map((val, idx) => val !== 0 ? idx + 6 : null).filter(x => x !== null));
    console.log('   Disabled columns:', colsActive.map((val, idx) => val === 0 ? idx + 6 : null).filter(x => x !== null));

    // Preparar FormData
    const formData = new FormData();
    formData.append("file", file);
    formData.append("colsActive", JSON.stringify(colsActive));

    // Verificar contenido de FormData
    console.log('\n FormData contents:');
    for (let pair of formData.entries()) {
        console.log(`   ${pair[0]}:`, pair[1]);
    }

    try {
        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) {
            validationMessage.textContent = 'Processing file...';
            validationMessage.style.display = 'block';
        }

        console.log('\n Sending POST to /upload...');
        const uploadResponse = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const uploadResult = await uploadResponse.json();
        console.log(' Server response:', uploadResult);

        if (!uploadResult.success) {
            console.error(' Upload failed:', uploadResult.error);
            showModal('error', 'Upload Error', uploadResult.error);
            if (validationMessage) validationMessage.style.display = 'none';
            pendingFile = null;
            pendingTotalColumns = 0;
            return;
        }

        // DEBUGGING: Verificar qué columnas procesó el servidor
        if (uploadResult.columns_used) {
            console.log('\nServer processed these columns:', uploadResult.columns_used);
        }

        currentMode = uploadResult.mode;
        maxGeneration = uploadResult.generations;

        console.log(`\n${'='.repeat(60)}`);
        console.log(` FILE UPLOADED SUCCESSFULLY`);
        console.log(`${'='.repeat(60)}`);
        console.log(`   Mode: ${currentMode}`);
        console.log(`   Generations: ${maxGeneration}`);
        console.log(`   Individuals: ${uploadResult.individuals}`);
        console.log(`${'='.repeat(60)}\n`);

        // Limpiar archivo pendiente
        pendingFile = null;
        pendingTotalColumns = 0;

        if (validationMessage) validationMessage.style.display = 'none';

        //Mostrar mensaje de éxito
        await showModal('success', 'File Uploaded Successfully',
            `File processed successfully!\n\n` +
            `Mode: ${currentMode}\n` +
            `Generations: ${maxGeneration}\n` +
            `Individuals: ${uploadResult.individuals}\n\n` +
            `Redirecting to visualization...`);

        //  Redirigir a la página de visualización
        console.log('Redirecting to visualization...');
        window.location.href = '/visualization';

    } catch (error) {
        console.error('Upload error:', error);
        showModal('error', 'Error', `Processing error: ${error.message}`);
        pendingFile = null;
        pendingTotalColumns = 0;
    }
}

function debugColumnConfig() {
    console.log('\n CURRENT COLUMN CONFIGURATION:');
    console.log('   colsActive:', colsActive);
    console.log('   nameRows:', nameRows);

    colsActive.forEach((val, idx) => {
        const status = val === 0 ? ' DISABLED' : `ACTIVE (column ${val})`;
        console.log(`   [${idx}] ${nameRows[idx]}: ${status}`);
    });
}

function confirmColumnSelection() {
    console.log("\nCONFIRMING COLUMN SELECTION");
    console.log("   Current colsActive:", JSON.stringify(colsActive));

    const activeCount = colsActive.filter(c => c !== 0).length;
    console.log(`   Active columns: ${activeCount}/8`);

    // Validar que al menos una columna esté activa
    if (activeCount === 0) {
        console.warn(" No columns selected!");
        showModal('warning', 'No Columns Selected',
            'You must select at least one optional column. Please select columns and try again.');
        return; //NO CERRAR EL MODAL si no hay columnas
    }

    //Cerrar modal SOLO si hay columnas activas
    closeCustomizationPopup();

    // Guardar en localStorage
    localStorage.setItem('hasCustomized', 'true');
    localStorage.setItem('colsActive', JSON.stringify(colsActive));

    console.log("Configuration saved to localStorage");

    // Debug
    debugColumnConfig();

    if (pendingFile) {
        console.log('\nPENDING FILE DETECTED - Processing with new configuration...');
        console.log(`   Pending file: ${pendingFile.name}`);
        console.log(`   Total columns: ${pendingTotalColumns}`);

        showModal('success', 'Configuration Saved',
            `Column configuration saved successfully.\nActive columns: ${activeCount}\n\nProcessing file...`);

        // Procesar archivo después de un breve delay para que se vea el mensaje
        setTimeout(() => {
            processAndUploadFile(true); // ← Skip validation porque usuario ya eligió
        }, 1500);

    } else {
        // No hay archivo pendiente, solo guardar
        console.log('\n  No pending file - configuration saved for next upload');

        showModal('success', 'Configuration Saved',
            `Column configuration saved successfully.\nActive columns: ${activeCount}\n\nYou can now upload a CSV file.`);
    }
}


// ========== CARGA Y VISUALIZACIÓN ==========
async function loadAndVisualizeData(keepSliderPosition = false) {
    try {
        const savedSliderValue = keepSliderPosition ? parseInt(document.getElementById("myRange")?.value || 0) : null;

        const vizResponse = await fetch("/visualize");
        const vizData = await vizResponse.json();

        if (!vizData.success) {
            showModal('error', 'Error de visualización', vizData.error);
            return;
        }

        currentVisualizationData = vizData;

        if (keepSliderPosition && savedSliderValue !== null) {
            const range = document.getElementById("myRange");
            const span = document.getElementById("myValue");
            if (range && span) {
                range.value = savedSliderValue;
                span.textContent = savedSliderValue;
            }
            currentFrame = savedSliderValue;

            if (savedSliderValue >= maxGeneration) {
                plotAllGenerations(vizData);
            } else {
                updateVisualizationToGeneration(savedSliderValue);
            }
        } else {
            plotAllGenerations(vizData);
        }

        updateLegend(vizData);

    } catch (error) {
        showModal('error', 'Error', `Error al visualizar: ${error.message}`);
    }
}

// ========== LEYENDA ==========
function generateHoverText(point, genKey) {
    // PRIMERA VALIDACIÓN: Verificar si el hover está habilitado
    const enableHover = document.getElementById('enable-hover')?.checked;

    // Si el hover está deshabilitado, no mostrar nada
    if (!enableHover) {
        return '';
    }

    // Si el hover está habilitado, continuar con la generación del texto
    let html = `<b style="font-size: 14px;">${genKey}</b><br><br>`;

    // Crear líneas de datos con formato consistente
    const data = [];

    if (point.training !== undefined && point.training !== null) {
        data.push(`Training:   ${point.training.toFixed(4)}`);
    }

    if (point.testing !== undefined && point.testing !== null) {
        data.push(`Testing:    ${point.testing.toFixed(4)}`);
    }

    if (point.validation !== undefined && point.validation !== null) {
        data.push(`Validation: ${point.validation.toFixed(4)}`);
    }

    if (point.size !== undefined && point.size !== null) {
        const sizeStr = Number.isInteger(point.size)
            ? point.size.toString()
            : point.size.toFixed(4);
        data.push(`Size:       ${sizeStr}`);
    }

    if (data.length > 0) {
        html += data.join('<br>');
    }

    // SEGUNDA VALIDACIÓN: Verificar si debe mostrar la expresión
    const hideSymbolic = document.getElementById('hide-symbolic')?.checked || false;

    // Solo mostrar la expresión si el hover está habilitado Y hide-symbolic está desmarcado
    if (!hideSymbolic && point.expression !== undefined && point.expression !== '' && point.expression !== null) {
        const expr = point.expression.length > 60
            ? point.expression.substring(0, 60) + '...'
            : point.expression;
        html += '<br>' + `<i>Expression: ${expr}</i>`;
    }

    return html;
}


// ========== VISUALIZACIÓN ==========
function plotAllGenerations(vizData) {
    const generations = vizData.generations;
    const mode = vizData.mode;

    console.log('🎨 plotAllGenerations called:');
    console.log('   Mode:', mode);
    console.log('   Generations:', Object.keys(generations).length);
    console.log('   Total points:', vizData.total_points);

    let traces = [];
    let totalPointsPlotted = 0;

    for (const [genKey, genData] of Object.entries(generations)) {
        if (tableSelectionMode && !selectedLegendItems.has(genKey)) {
            continue;
        }

        const points = genData.points;
        if (points.length === 0) continue;

        console.log(`   Gen "${genKey}": ${points.length} points`);

        // 🔥 DEBUG: Verificar valores de los primeros puntos
        if (points.length > 0) {
            console.log(`      Sample point 0:`, points[0]);
            if (points.length > 1) {
                console.log(`      Sample point 1:`, points[1]);
            }
        }

        let markerSymbol = 'circle';
        let baseMarkerSize = 8;
        let markerColor = genData.color;

        if (/target/i.test(genKey)) {
            markerSymbol = 'x';
            baseMarkerSize = 12;
            markerColor = '#10b981';
        } else if (/initial|gen\s*0$/i.test(genKey)) {
            markerSymbol = 'triangle-up';
            baseMarkerSize = 10;
            markerColor = '#3b82f6';
        } else if (/random/i.test(genKey)) {
            markerSymbol = 'triangle-down';
            baseMarkerSize = 10;
            markerColor = '#a855f7';
        } else if (/best/i.test(genKey)) {
            markerSymbol = 'star';
            baseMarkerSize = 12;
            markerColor = '#ef4444';
        }

        const customData = points.map(p => [genData.generation_number, p.id || 0]);

        const trace = {
            x: points.map(p => p.x),
            y: points.map(p => p.y),
            mode: "markers",
            name: genKey,
            marker: {
                size: ((mode === '3D') || (mode === '2D' && show3DGenerationView))
                    ? baseMarkerSize * markerScale * 0.5
                    : baseMarkerSize * markerScale,
                color: markerColor,
                symbol: markerSymbol,
                opacity: 0.8
            },
            text: points.map(p => generateHoverText(p, genKey)),
            hoverinfo: 'text',
            showlegend: false,
            hoverlabel: {
                bgcolor: '#fff',
                bordercolor: markerColor,
                font: {
                    family: 'monospace',
                    size: 12,
                    color: 'black'
                },
                align: 'left',
                namelength: -1
            },
            customdata: customData
        };

        // DETERMINAR SI ES 3D (modo nativo O vista 3D generacional)
        const is3DMode = (mode === '3D') || (mode === '2D' && show3DGenerationView);

        if (is3DMode) {
            trace.type = "scatter3d";

            if (mode === '3D' && !show3DGenerationView) {
                // Modo 3D nativo: usar Component 3 del CSV
                trace.z = points.map(p => p.z || 0);
            } else {
                // Vista 3D generacional: usar número de generación como eje Z
                trace.z = points.map(() => genData.generation_number);
            }
        } else {
            // Modo 2D normal
            trace.type = "scatter";
        }

        traces.push(trace);
        totalPointsPlotted += points.length;
    }

    console.log(`✅ Total traces created: ${traces.length}`);
    console.log(`✅ Total points plotted: ${totalPointsPlotted}`);

    if (showEvolution && evolutionTrace) {
        traces.push({ ...evolutionTrace, showlegend: false });
    }

    const layout = {
        title: {
            text: mode === '3D' ? `${t('projections3D')} ${t('semanticSpace')}` : `${t('projections2D')} ${t('semanticSpace')}`,
            font: { size: 20, color: 'white', family: 'Arial' }
        },
        paper_bgcolor: '#1e2329',
        plot_bgcolor: '#1e2329',
        font: { color: 'white' },
        // uirevision: keeps zoom/pan/camera when Plotly.react updates data/layout
        uirevision: 'main-viz',
        hovermode: 'closest',
        showlegend: false,
        margin: { l: 60, r: 20, t: 60, b: 50 },
        hoverlabel: {
            bgcolor: '#fff',
            bordercolor: 'black',
            font: {
                family: 'monospace',
                size: 12,
                color: 'black'
            }
        }
    };

    // DETERMINAR SI NECESITAMOS LAYOUT 3D
    const is3DMode = (mode === '3D') || (mode === '2D' && show3DGenerationView);

    if (is3DMode) {
        // Configuración 3D (funciona para ambos casos)
        const zAxisTitle = (mode === '3D' && !show3DGenerationView) ? 'Component 3' : 'Generation';

        if (mode === '3D') {
            layout.scene = {
                xaxis: {
                    title: 'Component 1',
                    gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                    backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
                },
                yaxis: {
                    title: 'Component 2',
                    gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                    backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
                },
                zaxis: {
                    title: zAxisTitle,
                    gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                    backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
                },
                bgcolor: '#1e2329',
                camera: {
                    // Si está rotando, usar el ángulo actual para mantener la rotación
                    eye: isRotating ? {
                        x: userZoomLevel * Math.cos(rotationAngle),
                        y: userZoomLevel * Math.sin(rotationAngle),
                        z: userElevation
                    } : { x: 1.5, y: 1.5, z: 1.5 },  // Más cerca que el default (2, 2, 2)
                    center: { x: 0, y: 0, z: 0 }
                },
                aspectmode: 'cube'  // Mantiene proporciones al hacer zoom
            };
        } else {
            // Vista 2D normal
            layout.xaxis = {
                title: 'Component 1',
                gridcolor: 'rgba(0,0,0,0.15)',      // ← Negro semi-transparente
                color: 'white',                      // ← Texto negro
                zerolinecolor: 'rgba(0,0,0,0.3)'    // ← Línea cero negra
            };
            layout.yaxis = {
                title: 'Component 2',
                gridcolor: 'rgba(0,0,0,0.15)',      // ← Negro semi-transparente
                color: 'white',                      // ← Texto negro
                zerolinecolor: 'rgba(0,0,0,0.3)'    // ← Línea cero negra
            };
        }
    }

    const plotDiv = document.getElementById('main-plot');
    if (plotDiv) {
        const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
            displaylogo: false,
            scrollZoom: true,
            toImageButtonOptions: {
                format: 'svg', // Intenta SVG primero (funcionará para 2D)
                filename: `semantic_space_${currentMode}_${new Date().toISOString().slice(0, 10)}`,

                // --- Dimensiones Base ---
                // (Una proporción 4:3 es más común para pósters que 16:9)
                height: 1200, // 
                width: 1600,  // 

                // Al exportar las 3D (que fuerza PNG), multiplicará las dimensiones
                // (1600px * 5) x (1200px * 5) = 8000 x 6000 píxeles.
                // ¡Esto es altísima calidad para impresión!
                scale: 5
            }
        };

        // Explicitly carry over current axis ranges/camera so zoom/pan is preserved.
        // Plotly.react replaces the layout object, which resets auto-range if we don't do this.
        const hasExistingPlot = plotDiv.data && plotDiv.data.length > 0;
        if (hasExistingPlot) {
            if (!is3DMode) {
                if (plotDiv.layout?.xaxis?.range) {
                    layout.xaxis = layout.xaxis || {};
                    layout.xaxis.range = [...plotDiv.layout.xaxis.range];
                    layout.xaxis.autorange = false;
                }
                if (plotDiv.layout?.yaxis?.range) {
                    layout.yaxis = layout.yaxis || {};
                    layout.yaxis.range = [...plotDiv.layout.yaxis.range];
                    layout.yaxis.autorange = false;
                }
            } else if (!isRotating && plotDiv.layout?.scene?.camera) {
                layout.scene = layout.scene || {};
                layout.scene.camera = JSON.parse(JSON.stringify(plotDiv.layout.scene.camera));
            }
        }

        console.log('📊 Rendering plot...');
        if (hasExistingPlot) {
            Plotly.react(plotDiv, traces, layout, config);
        } else {
            Plotly.newPlot(plotDiv, traces, layout, config);
        }

        // NOTE: do NOT register plotly_relayout here – it would accumulate a new
        // handler on every call to plotAllGenerations, eventually blocking interaction.

        console.log('✅ Plot rendered successfully');
    } else {
        console.error('❌ Plot div not found: main-plot');
    }
}

// ========== ACTUALIZAR VISUALIZACIÓN A GENERACIÓN ESPECÍFICA ==========
function updateVisualizationToGeneration(targetGen) {
    if (!currentVisualizationData) return;

    const generations = currentVisualizationData.generations;
    const mode = currentVisualizationData.mode;

    let traces = [];

    for (const [genKey, genData] of Object.entries(generations)) {
        const genNum = genData.generation_number;

        if (tableSelectionMode && !selectedLegendItems.has(genKey)) {
            continue;
        }

        if (genNum < 0 || genNum <= targetGen) {
            const points = genData.points;
            if (points.length === 0) continue;

            let markerSymbol = 'circle';
            let baseMarkerSize = 8; // ⭐ Tamaño base
            let markerColor = genData.color;

            if (/target/i.test(genKey)) {
                markerSymbol = 'x';
                baseMarkerSize = 12;
                markerColor = '#10b981';
            } else if (/initial|gen\s*0$/i.test(genKey)) {
                markerSymbol = 'triangle-up';
                baseMarkerSize = 10;
                markerColor = '#3b82f6';
            } else if (/random/i.test(genKey)) {
                markerSymbol = 'triangle-down';
                baseMarkerSize = 10;
                markerColor = '#a855f7';
            } else if (/best/i.test(genKey)) {
                markerSymbol = 'star';
                baseMarkerSize = 12;
                markerColor = '#ef4444';
            }

            const trace = {
                x: points.map(p => p.x),
                y: points.map(p => p.y),
                mode: "markers",
                name: genKey,
                marker: {
                    size: ((mode === '3D') || (currentMode === '2D' && show3DGenerationView))
                        ? baseMarkerSize * markerScale * 0.5
                        : baseMarkerSize * markerScale,
                    color: markerColor,
                    color: markerColor,
                    symbol: markerSymbol,
                    opacity: 0.8
                },
                text: points.map(p => generateHoverText(p, genKey)),
                hoverinfo: 'text',
                showlegend: false,
                customdata: points.map(p => [genData.generation_number, p.id || 0])
            };

            // Determinar si es 3D
            const is3DMode = (mode === '3D') || (currentMode === '2D' && show3DGenerationView);

            if (is3DMode) {
                trace.type = "scatter3d";

                if (mode === '3D' && !show3DGenerationView) {
                    // Modo 3D nativo
                    trace.z = points.map(p => p.z || 0);
                } else {
                    // Vista 3D generacional
                    trace.z = points.map(() => genData.generation_number);
                }
            } else {
                trace.type = "scatter";
            }

            traces.push(trace)
        }
    }

    if (showEvolution && evolutionTrace) {
        const filteredEvolutionTrace = filterEvolutionTraceToGen(evolutionTrace, targetGen);
        if (filteredEvolutionTrace) {
            traces.push({ ...filteredEvolutionTrace, showlegend: false });
        }
    }

    const is3DMode = (mode === '3D') || (currentMode === '2D' && show3DGenerationView);

    const layout = {
        title: {
            text: `${mode} Projections (Gen ${targetGen})`,
            font: { size: 20, color: 'white', family: 'Arial' }
        },
        paper_bgcolor: '#1e2329',
        plot_bgcolor: '#1e2329',
        font: { color: 'white' },
        // uirevision: keeps zoom/pan/camera when Plotly.react updates data/layout
        uirevision: 'main-viz',
        hovermode: 'closest',
        showlegend: false,
        margin: { l: 60, r: 20, t: 60, b: 50 }
    };

    if (is3DMode) {
        const zAxisTitle = (mode === '3D' && !show3DGenerationView) ? 'Component 3' : 'Generation';

        layout.scene = {
            xaxis: {
                title: 'Component 1',
                gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
            },
            yaxis: {
                title: 'Component 2',
                gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
            },
            zaxis: {
                title: zAxisTitle,
                gridcolor: 'rgba(0,0,0,0.2)',           // ← Negro
                backgroundcolor: 'rgba(255,255,255,0.3)' // ← Fondo claro
            },
            bgcolor: '#1e2329',
            camera: {
                // Si está rotando, usar el ángulo actual para mantener la rotación
                eye: isRotating ? {
                    x: userZoomLevel * Math.cos(rotationAngle),
                    y: userZoomLevel * Math.sin(rotationAngle),
                    z: userElevation
                } : { x: 1.5, y: 1.5, z: 1.5 },  // Más cerca que el default (2, 2, 2)
                center: { x: 0, y: 0, z: 0 }
            },
            aspectmode: 'cube'  // Mantiene proporciones al hacer zoom
        };
    } else {
        layout.xaxis = {
            title: 'Component 1',
            gridcolor: 'rgba(0,0,0,0.15)',      // ← Negro
            color: 'white',                      // ← Texto negro
            zerolinecolor: 'rgba(0,0,0,0.3)'
        };
        layout.yaxis = {
            title: 'Component 2',
            gridcolor: 'rgba(0,0,0,0.15)',      // ← Negro
            color: 'white',                      // ← Texto negro
            zerolinecolor: 'rgba(0,0,0,0.3)'
        };
    }

    const plotDiv = document.getElementById('main-plot');
    if (plotDiv) {
        // Carry over current ranges so zoom/pan is preserved across re-renders
        if (!is3DMode) {
            if (plotDiv.layout?.xaxis?.range) {
                layout.xaxis = layout.xaxis || {};
                layout.xaxis.range = [...plotDiv.layout.xaxis.range];
                layout.xaxis.autorange = false;
            }
            if (plotDiv.layout?.yaxis?.range) {
                layout.yaxis = layout.yaxis || {};
                layout.yaxis.range = [...plotDiv.layout.yaxis.range];
                layout.yaxis.autorange = false;
            }
        } else if (!isRotating && plotDiv.layout?.scene?.camera) {
            layout.scene = layout.scene || {};
            layout.scene.camera = JSON.parse(JSON.stringify(plotDiv.layout.scene.camera));
        }
        Plotly.react(plotDiv, traces, layout);
    }
}

// ========== EVOLUCIÓN - FUNCIONES AUXILIARES ==========
async function loadEvolutionTrace() {
    try {
        const response = await fetch('/api/evolution');
        const result = await response.json();

        if (!result.success) {
            showModal('error', 'Error', result.error || 'No evolution data available');
            showEvolution = false;
            return;
        }

        const data = result.evolution_data;
        const mode = currentMode;

        const is3DMode = (mode === '3D') || (mode === '2D' && show3DGenerationView);

        if (is3DMode) {
            evolutionTrace = {
                x: data.x,
                y: data.y,
                z: show3DGenerationView
                    ? data.text.map(t => {
                        const match = t.match(/Generation:\s*(\d+)/);
                        return match ? parseInt(match[1]) : 0;
                    })
                    : (data.z || []),
                mode: 'markers+lines',
                type: 'scatter3d',
                name: 'Evolution',
                marker: { symbol: 'diamond', size: 5, color: '#fff' },
                line: { color: '#fff', width: 2 },
                text: data.text,
                hoverinfo: 'text',
                hoverlabel: {
                    bgcolor: 'rgba(0,0,0,0.9)',
                    bordercolor: 'black',
                    font: { color: 'black', size: 12, family: 'Arial' }
                },
                showlegend: false
            };
        } else {
            evolutionTrace = {
                x: data.x,
                y: data.y,
                mode: 'markers+lines',
                type: 'scatter',
                name: 'Evolution',
                marker: { symbol: 'diamond', size: 10, color: '#fff' },
                line: { color: '#fff', width: 2 },
                text: data.text,
                hoverinfo: 'text',
                hoverlabel: {
                    bgcolor: 'rgba(0,0,0,0.9)',
                    bordercolor: 'black',
                    font: { color: 'black', size: 12, family: 'Arial' }
                },
                showlegend: false
            };
        }

        // For 3D: add the trace with Plotly.addTraces to avoid reinitializing the 3D scene.
        // A full Plotly.react in 3D mode resets the WebGL drag/zoom handlers, breaking interaction.
        const plotDivEvo = document.getElementById('main-plot');
        const is3DActive = (currentMode === '3D') || (currentMode === '2D' && show3DGenerationView);
        if (plotDivEvo && is3DActive && plotDivEvo.data && plotDivEvo.data.length > 0) {
            // Remove old separately-added evolution trace if any
            if (evolutionTraceIndex >= 0 && evolutionTraceIndex < plotDivEvo.data.length) {
                await Plotly.deleteTraces(plotDivEvo, evolutionTraceIndex);
            }
            await Plotly.addTraces(plotDivEvo, { ...evolutionTrace, showlegend: false });
            evolutionTraceIndex = plotDivEvo.data.length - 1;
        } else {
            // For 2D: full re-render is safe
            evolutionTraceIndex = -1;
            const rangeEl = document.getElementById("myRange");
            const currentSliderValue = rangeEl ? parseInt(rangeEl.value) : maxGeneration;
            if (currentSliderValue >= maxGeneration) {
                plotAllGenerations(currentVisualizationData);
            } else {
                updateVisualizationToGeneration(currentSliderValue);
            }
        }
    } catch (error) {
        console.error('Error loading evolution:', error);
        showModal('error', 'Error', `Error: ${error.message}`);
    }
}

function filterEvolutionTraceToGen(trace, targetGen) {
    if (!trace || !trace.text) return null;

    const generations = trace.text.map(t => {
        const match = t.match(/Generation:\s*(\d+)/);
        return match ? parseInt(match[1]) : 0;
    });

    const filteredIndices = generations.map((g, i) => g <= targetGen ? i : -1).filter(i => i >= 0);

    if (filteredIndices.length === 0) return null;

    const filteredTrace = {
        ...trace,
        x: filteredIndices.map(i => trace.x[i]),
        y: filteredIndices.map(i => trace.y[i]),
        text: filteredIndices.map(i => trace.text[i])
    };

    if (trace.z) {
        filteredTrace.z = filteredIndices.map(i => trace.z[i]);
    }

    return filteredTrace;
}

// ========== HANDLERS DE BOTONES ==========
function handlePlayButton() {
    console.log('handlePlayButton called');

    const range = document.getElementById("myRange");
    const span = document.getElementById("myValue");
    const playButton = document.getElementById('playButton');

    if (!currentVisualizationData) {
        console.log('No data available');
        showModal('error', 'Error', 'No data loaded. Please upload a CSV file first.');
        return;
    }

    console.log('isPlaying:', isPlaying);
    console.log('maxGeneration:', maxGeneration);
    console.log('currentFrame:', currentFrame);

    if (isPlaying) {
        // Pausar
        clearInterval(animationInterval);
        animationInterval = null;  // Limpiar referencia para que rotación continue
        isPlaying = false;
        if (playButton) {
            playButton.textContent = t('play');
            // Remover clase verde y agregar clase indigo
            playButton.classList.remove('bg-green-600', 'hover:bg-green-700');
            playButton.classList.add('bg-gradient-to-r', 'from-indigo-600', 'to-indigo-700', 'hover:from-indigo-700', 'hover:to-indigo-800');
        }
        console.log('Animation paused');
    } else {
        // Reproducir
        isPlaying = true;
        if (playButton) {
            playButton.textContent = t('pause');
            // Remover gradiente y agregar verde sólido
            playButton.classList.remove('bg-gradient-to-r', 'from-indigo-600', 'to-indigo-700', 'hover:from-indigo-700', 'hover:to-indigo-800');
            playButton.classList.add('bg-indigo-600', 'hover:bg-indigo-700');
        }

        // Si estamos al final, reiniciar
        if (currentFrame >= maxGeneration) {
            currentFrame = 0;
            console.log('Restarting animation from 0');
        }

        console.log('Animation started from frame:', currentFrame);

        animationInterval = setInterval(() => {
            console.log('Animation frame:', currentFrame, 'of', maxGeneration);

            if (currentFrame >= maxGeneration) {
                clearInterval(animationInterval);
                animationInterval = null;  // Limpiar referencia para que rotación continue
                isPlaying = false;
                if (playButton) {
                    playButton.textContent = t('play');
                    playButton.classList.remove('bg-green-600', 'hover:bg-green-700');
                    playButton.classList.add('bg-gradient-to-r', 'from-indigo-600', 'to-indigo-700', 'hover:from-indigo-700', 'hover:to-indigo-800');
                }
                console.log('Animation completed');
                return;
            }

            // Avanzar rotación dentro del intervalo de play para evitar conflicto con Plotly.react
            if (isRotating) {
                rotationAngle += ROTATION_SPEED * 4;  // Más rápido porque se llama cada 200ms
                if (rotationAngle >= Math.PI * 2) rotationAngle -= Math.PI * 2;
            }

            currentFrame += 10;
            if (currentFrame > maxGeneration) {
                currentFrame = maxGeneration;
            }
            if (range && span) {
                range.value = currentFrame;
                span.textContent = currentFrame;
            }
            updateVisualizationToGeneration(currentFrame);

        }, 200);
    }
}

function handleShowAllButton() {
    const range = document.getElementById("myRange");
    const span = document.getElementById("myValue");
    const playButton = document.getElementById('playButton');

    if (!currentVisualizationData) {
        showModal('error', 'Error', 'No data loaded. Please upload a CSV file first.');
        return;
    }

    // Pausar animación si está corriendo
    if (isPlaying) {
        clearInterval(animationInterval);
        animationInterval = null;
        isPlaying = false;
        if (playButton) playButton.textContent = t('play');
    }

    if (range && span) {
        range.value = maxGeneration;
        span.textContent = maxGeneration;
    }
    currentFrame = maxGeneration;
    plotAllGenerations(currentVisualizationData);
}

// ========== ROTACIÓN 3D ==========
function handleRotateButton() {
    const is3DMode = (currentMode === '3D') || (currentMode === '2D' && show3DGenerationView);
    if (!is3DMode) {
        showModal('error', 'Not Available', '3D rotation only works in 3D mode or 3D Generation View.');
        return;
    }

    if (isRotating) {
        stopRotation();
    } else {
        startRotation('main-plot');
    }
}

function startRotation(plotDivId) {
    const plotDiv = document.getElementById(plotDivId);
    if (!plotDiv) return;

    isRotating = true;

    // Initialise from the current camera state so we don't jump on start
    const currentEye = plotDiv.layout?.scene?.camera?.eye;
    if (currentEye) {
        const r = Math.sqrt(currentEye.x * currentEye.x + currentEye.y * currentEye.y);
        userZoomLevel = (r > 0.1) ? r : ROTATION_RADIUS;
        userElevation = currentEye.z ?? ROTATION_Z;
        rotationAngle = Math.atan2(currentEye.y, currentEye.x);
    } else {
        userZoomLevel = ROTATION_RADIUS;
        userElevation = ROTATION_Z;
    }

    // Pause relayout during user drag so auto-rotation and manual drag don't fight.
    // On mouseup, we sync zoom/elevation from wherever the camera landed.
    function onDragStart(e) {
        if (e.target.closest && e.target.closest('.modebar')) return;
        isRotationPaused = true;
    }
    function onDragEnd() {
        if (!isRotationPaused) return;
        const eye = plotDiv.layout?.scene?.camera?.eye;
        if (eye) {
            const r = Math.sqrt(eye.x * eye.x + eye.y * eye.y);
            if (r > 0.1) userZoomLevel = r;
            userElevation = eye.z ?? userElevation;
            rotationAngle = Math.atan2(eye.y, eye.x);
        }
        isRotationPaused = false;
    }
    plotDiv._rotationDragHandler = onDragStart;
    plotDiv._rotationDragEndHandler = onDragEnd;
    plotDiv.addEventListener('mousedown', onDragStart);
    document.addEventListener('mouseup', onDragEnd);

    // Capture scroll-wheel zoom so it works during rotation.
    // Plotly's internal scroll handler changes WebGL camera state but our
    // periodic Plotly.relayout overrides it before it is reflected in
    // plotDiv.layout. By intercepting wheel ourselves we update userZoomLevel
    // directly, so the very next rotation frame uses the correct radius.
    function onWheelZoom(e) {
        const factor = e.deltaY > 0 ? 1.08 : 0.93; // scroll down = zoom out
        userZoomLevel = Math.max(0.2, Math.min(10, userZoomLevel * factor));
    }
    plotDiv._rotationWheelHandler = onWheelZoom;
    plotDiv.addEventListener('wheel', onWheelZoom, { passive: true });

    const rotateBtn = document.getElementById('rotateButton');
    if (rotateBtn) {
        rotateBtn.textContent = t('stopRotate');
        rotateBtn.classList.add('bg-red-500/30', 'border-red-500/30');
        rotateBtn.classList.remove('bg-white/10', 'border-white/10');
    }

    let lastRotationTime = 0;

    function rotateFrame(timestamp) {
        if (timestamp - lastRotationTime < 33) {
            rotationAnimFrameId = requestAnimationFrame(rotateFrame);
            return;
        }
        lastRotationTime = timestamp;

        rotationAngle += ROTATION_SPEED;
        if (rotationAngle >= Math.PI * 2) rotationAngle -= Math.PI * 2;

        // Si Play está activo, solo actualizar el ángulo.
        if (animationInterval) {
            rotationAnimFrameId = requestAnimationFrame(rotateFrame);
            return;
        }

        if (!isRotating) return;

        // Paused during user drag: angle keeps incrementing, camera stays where user left it.
        if (isRotationPaused) {
            rotationAnimFrameId = requestAnimationFrame(rotateFrame);
            return;
        }

        const eye = {
            x: userZoomLevel * Math.cos(rotationAngle),
            y: userZoomLevel * Math.sin(rotationAngle),
            z: userElevation
        };

        Plotly.relayout(plotDiv, { 'scene.camera.eye': eye });
        rotationAnimFrameId = requestAnimationFrame(rotateFrame);
    }

    rotationAnimFrameId = requestAnimationFrame(rotateFrame);
}

function stopRotation() {
    isRotating = false;
    if (rotationAnimFrameId) {
        cancelAnimationFrame(rotationAnimFrameId);
        rotationAnimFrameId = null;
    }

    const plotDiv = document.getElementById('main-plot');
    if (plotDiv && plotDiv._rotationDragHandler) {
        plotDiv.removeEventListener('mousedown', plotDiv._rotationDragHandler);
        plotDiv._rotationDragHandler = null;
    }
    if (plotDiv && plotDiv._rotationDragEndHandler) {
        document.removeEventListener('mouseup', plotDiv._rotationDragEndHandler);
        plotDiv._rotationDragEndHandler = null;
    }
    if (plotDiv && plotDiv._rotationWheelHandler) {
        plotDiv.removeEventListener('wheel', plotDiv._rotationWheelHandler);
        plotDiv._rotationWheelHandler = null;
    }
    isRotationPaused = false;

    const rotateBtn = document.getElementById('rotateButton');
    if (rotateBtn) {
        rotateBtn.textContent = t('rotate');
        rotateBtn.classList.remove('bg-red-500/30', 'border-red-500/30');
        rotateBtn.classList.add('bg-white/10', 'border-white/10');
    }
}

async function handleEvolutionButton() {
    if (!currentVisualizationData) {
        showModal('error', 'Error', 'No data loaded');
        return;
    }

    try {
        showEvolution = !showEvolution;

        if (showEvolution) {
            this.textContent = t('hideEvolution');
            await loadEvolutionTrace();
        } else {
            this.textContent = t('evolutionBest') + '\n' + t('solution');
            evolutionTrace = null;

            const plotDivHide = document.getElementById('main-plot');
            const is3DActive = (currentMode === '3D') || (currentMode === '2D' && show3DGenerationView);

            if (plotDivHide && is3DActive && evolutionTraceIndex >= 0 &&
                evolutionTraceIndex < (plotDivHide.data || []).length) {
                // Remove just the trace so zoom/drag stays intact
                await Plotly.deleteTraces(plotDivHide, evolutionTraceIndex);
                evolutionTraceIndex = -1;
            } else {
                evolutionTraceIndex = -1;
                const range = document.getElementById("myRange");
                const currentSliderValue = range ? parseInt(range.value) : maxGeneration;
                if (currentSliderValue >= maxGeneration) {
                    plotAllGenerations(currentVisualizationData);
                } else {
                    updateVisualizationToGeneration(currentSliderValue);
                }
            }
        }
    } catch (error) {
        showModal('error', 'Error', `Error loading evolution: ${error.message}`);
    }
}

async function handleReductionMethodChange(method) {
    console.log('\n' + '='.repeat(60));
    console.log('🔧 HANDLE REDUCTION METHOD CHANGE');
    console.log('='.repeat(60));
    console.log('Method requested:', method);
    console.log('Timestamp:', new Date().toISOString());

    // ✅ FLAG GLOBAL para prevenir llamadas simultáneas
    if (isChangingReductionMethod) {
        console.log('🛑 BLOCKED: Another reduction is already in progress');
        return;
    }
    isChangingReductionMethod = true;

    if (!method || typeof method !== 'string') {
        console.error('❌ Invalid method:', method);
        return;
    }

    if (!currentVisualizationData) {
        console.warn('⚠️ No data available yet');
        showModal('error', 'No Data', 'Please upload a CSV file first.');
        return;
    }

    try {
        // Mostrar mensaje de carga
        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) {
            // FIX: Mensaje específico para "none"
            if (method === 'none') {
                validationMessage.textContent = '🔄 Restoring original CSV data...';
            } else {
                validationMessage.textContent = `Applying ${method.toUpperCase()}...`;
            }
            validationMessage.style.display = 'block';
        }

        await new Promise(resolve => setTimeout(resolve, 300));

        // Guardar posición del slider
        const range = document.getElementById("myRange");
        const savedSliderValue = range ? parseInt(range.value) : maxGeneration;
        console.log('Current slider value:', savedSliderValue);

        // Obtener colormap
        const colorPaletteSelect = document.getElementById('color-palette');
        const colormap = colorPaletteSelect ? colorPaletteSelect.value : 'spectrum';

        // Preparar payload
        const payload = {
            method: method,  // 🔥 Puede ser "none", "pca", "tsne", "umap", "kernelpca"
            n_components: currentMode === '3D' ? 3 : 2,
            colormap: colormap
        };

        console.log('📦 Payload to send:', JSON.stringify(payload, null, 2));

        // Configurar timeout
        const controller = new AbortController();
        const timeoutId = setTimeout(() => {
            console.error('⏱️ Request timeout after 30 seconds');
            controller.abort();
        }, 30000);

        console.log('🌐 Sending POST request to /api/change_method...');
        const startTime = Date.now();

        const response = await fetch('/api/change_method', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify(payload),
            signal: controller.signal
        });

        clearTimeout(timeoutId);
        const endTime = Date.now();
        console.log(`⏱️ Request completed in ${endTime - startTime}ms`);

        // Verificar status HTTP
        if (!response.ok) {
            let errorMessage = `HTTP ${response.status}: ${response.statusText}`;

            try {
                const errorData = await response.json();
                console.error('❌ Server error response:', errorData);
                errorMessage = errorData.error || errorMessage;
            } catch (e) {
                console.error('Could not parse error response:', e);
            }

            throw new Error(errorMessage);
        }

        // Parsear respuesta
        console.log('📥 Parsing response...');
        const result = await response.json();
        console.log('✅ Response parsed:', result);

        if (!result.success) {
            console.error('❌ Operation failed:', result.error);
            showModal('error', 'Error', result.error || 'Unknown error occurred');
            if (validationMessage) validationMessage.style.display = 'none';
            return;
        }

        // Actualizar visualización
        if (result.visualization && result.visualization.success) {
            console.log('📊 Updating visualization...');
            currentVisualizationData = result.visualization;

            const span = document.getElementById("myValue");
            if (range && span) {
                range.value = savedSliderValue;
                span.textContent = savedSliderValue;
            }
            currentFrame = savedSliderValue;

            if (savedSliderValue >= maxGeneration) {
                plotAllGenerations(currentVisualizationData);
            } else {
                updateVisualizationToGeneration(savedSliderValue);
            }

            updateLegend(currentVisualizationData);
            console.log('✅ Visualization updated');
        }

        // Recargar evolution si es necesario
        if (showEvolution && result.should_reload_evolution) {
            console.log('🔄 Reloading evolution trace...');
            evolutionTrace = null;
            await loadEvolutionTrace();
        }
        if (showConvergence) {
            console.log('🔄 Reloading convergence plot...');
            await loadConvergencePlot();
        }
        // Mostrar mensaje de éxito
        let successMessage, successTitle;

        if (method === 'none') {
            successTitle = 'Data Restored';
            successMessage = 'Showing original CSV data (no dimensionality reduction)';
        } else {
            successTitle = 'Method Applied';
            successMessage = `${method.toUpperCase()} applied successfully`;
        }

        showModal('success', successTitle, successMessage);

        if (validationMessage) validationMessage.style.display = 'none';

        console.log('='.repeat(60));
        console.log('✅ SUCCESS: Method change completed');
        console.log('='.repeat(60) + '\n');

    } catch (error) {
        console.error('\n' + '='.repeat(60));
        console.error('💥 ERROR in handleReductionMethodChange:');
        console.error('='.repeat(60));
        console.error('Error type:', error.name);
        console.error('Error message:', error.message);
        console.error('Stack trace:', error.stack);
        console.error('='.repeat(60) + '\n');

        let errorMessage = 'Error changing reduction method';
        if (error.name === 'AbortError') {
            errorMessage = 'Request timeout - the operation took too long';
        } else if (error.message.includes('Failed to fetch')) {
            errorMessage = 'Server connection lost. Please check your connection.';
        } else {
            errorMessage = error.message;
        }

        showModal('error', 'Error', errorMessage);

        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) validationMessage.style.display = 'none';

        // Revertir slider a None solo si hubo error crítico
        const reductionSlider = document.getElementById('reduction-method');
        const reductionLabel = document.getElementById('m-reduction');
        if (reductionSlider && reductionLabel && method !== 'none') {
            reductionSlider.value = 0;
            reductionLabel.textContent = 'None';
        }
    } finally {
        isChangingReductionMethod = false; // ✅ Liberar flag
    }
}

async function handleToggle3DGenerationView() {
    const toggleBtn = this;

    if (!currentVisualizationData) {
        showModal('error', 'Error', 'No data loaded');
        return;
    }

    // Solo funciona en modo 2D
    if (currentMode === '3D') {
        showModal('error', 'Not Available', 'This feature is only for 2D visualizations');
        return;
    }

    try {
        show3DGenerationView = !show3DGenerationView;

        if (show3DGenerationView) {
            toggleBtn.textContent = t('backTo2D');
            toggleBtn.classList.remove('bg-indigo-600', 'hover:bg-indigo-700');
            toggleBtn.classList.add('bg-purple-600', 'hover:bg-purple-700');
        } else {
            toggleBtn.textContent = t('threeDGenView');
            toggleBtn.classList.remove('bg-purple-600', 'hover:bg-purple-700');
            toggleBtn.classList.add('bg-indigo-600', 'hover:bg-indigo-700');
        }
        // Si hay evolution trace activa, recargarla para el nuevo modo
        if (showEvolution && evolutionTrace) {
            await loadEvolutionTrace();
        }
        // Re-renderizar
        const range = document.getElementById("myRange");
        const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

        if (currentSliderValue >= maxGeneration) {
            plotAllGenerations(currentVisualizationData);
        } else {
            updateVisualizationToGeneration(currentSliderValue);
        }

        // Actualizar visibilidad del botón de rotación
        updateRotateButtonVisibility();

    } catch (error) {
        showModal('error', 'Error', `Error toggling view: ${error.message}`);
    }
}

async function handleColormapChange() {
    const colormap = this.value;

    if (!currentVisualizationData) return;

    try {
        const range = document.getElementById("myRange");
        const savedSliderValue = range ? parseInt(range.value) : maxGeneration;

        const response = await fetch('/api/config/colormap', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ colormap: colormap })
        });

        const result = await response.json();

        if (result.success) {
            const vizResponse = await fetch("/visualize");
            const vizData = await vizResponse.json();

            if (vizData.success) {
                currentVisualizationData = vizData;

                const span = document.getElementById("myValue");
                if (range && span) {
                    range.value = savedSliderValue;
                    span.textContent = savedSliderValue;
                }
                currentFrame = savedSliderValue;

                if (savedSliderValue >= maxGeneration) {
                    plotAllGenerations(currentVisualizationData);
                } else {
                    updateVisualizationToGeneration(savedSliderValue);
                }

                updateLegend(currentVisualizationData);

                if (showEvolution) {
                    evolutionTrace = null;
                    await loadEvolutionTrace();
                }
                if (showConvergence) {
                    await loadConvergencePlot();
                }
            }
        }

    } catch (error) {
        console.error('Error changing colormap:', error);
        showModal('error', 'Error', `Error al cambiar colormap: ${error.message}`);
    }

}

async function loadAndVisualizeData(keepSliderPosition = false) {
    try {
        // Guardar posición actual si keepSliderPosition es true
        const savedSliderValue = keepSliderPosition ? parseInt(range.value) : null;

        // Obtener datos de visualización
        const vizResponse = await fetch("/visualize");
        const vizData = await vizResponse.json();

        if (!vizData.success) {
            showModal('error', 'Error de visualización', vizData.error);
            return;
        }

        currentVisualizationData = vizData;

        // Si keepSliderPosition es true, usar el valor guardado
        if (keepSliderPosition && savedSliderValue !== null) {
            range.value = savedSliderValue;
            span.textContent = savedSliderValue;
            currentFrame = savedSliderValue;

            if (savedSliderValue >= maxGeneration) {
                plotAllGenerations(vizData);
            } else {
                updateVisualizationToGeneration(savedSliderValue);
            }
        } else {
            // Crear visualización inicial (todas las generaciones)
            plotAllGenerations(vizData);
        }

        // Actualizar leyenda
        updateLegend(vizData);

    } catch (error) {
        showModal('error', 'Error', `Error al visualizar: ${error.message}`);
    }
}

// ========== VARIABLES GLOBALES PARA HOVER ==========
let defaultSizes = [];
let hoverTimeout;
let lastMousePos = { x: 0, y: 0 };
let hoverActivated = false;
let eventosAsignadosConvergence = false;
let convergenceTraces = []; // Almacenar trazas para animación

// ========== FUNCIÓN MEJORADA PARA CARGAR CONVERGENCIA CON ANIMACIÓN ==========
async function loadConvergencePlot() {
    try {
        const response = await fetch('/api/convergence');
        const result = await response.json();

        if (!result.success) {
            showModal('error', 'Error', 'No convergence data available');
            return;
        }

        const data = result.convergence_data;
        convergenceTraces = []; // Reset traces

        // Inicializar el plot vacío primero
        const layout = {
            title: {
                text: 'Fitness Convergence',
                font: { size: 20, color: 'white', family: 'Arial' }
            },
            xaxis: {
                title: 'Generation',
                gridcolor: 'rgba(0,0,0,0.1)',
                color: 'white'
            },
            yaxis: {
                title: 'Fitness',
                gridcolor: 'rgba(0,0,0,0.1)',
                color: 'white'
            },
            paper_bgcolor: '#1e2329',
            plot_bgcolor: '#1e2329',
            font: { color: 'white' },
            margin: { l: 50, r: 50, t: 60, b: 50 },
            hovermode: 'closest'
        };

        const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
            displaylogo: false,
            scrollZoom: true,
            toImageButtonOptions: {
                format: 'svg',
                filename: `fitness_convergence_${new Date().toISOString().slice(0, 10)}`,
                height: 1200,
                width: 1600,
                scale: 5
            }
        };

        // Crear plot vacío
        await Plotly.newPlot('convergenceDiv', [], layout, config);

        // Preparar todas las trazas
        if (currentVisualizationData && currentVisualizationData.generations) {
            const generations = currentVisualizationData.generations;
            const genEntries = Object.entries(generations).sort((a, b) => {
                return a[1].generation_number - b[1].generation_number;
            });

            const numericGens = genEntries.filter(([_, genData]) => genData.generation_number >= 0);

            for (let i = 0; i < numericGens.length; i++) {
                const [genKey, genData] = numericGens[i];
                const genNum = genData.generation_number;

                const startIndex = data.generation.indexOf(genNum);
                let endIndex;

                if (i < numericGens.length - 1) {
                    endIndex = data.generation.indexOf(numericGens[i + 1][1].generation_number);
                } else {
                    endIndex = data.generation.length - 1;
                }

                if (startIndex !== -1 && endIndex !== -1) {
                    // Best Fitness trace
                    convergenceTraces.push({
                        x: data.generation.slice(startIndex, endIndex + 1),
                        y: data.best_fitness.slice(startIndex, endIndex + 1),
                        mode: 'lines+markers',
                        name: 'Best Fitness',
                        line: { color: genData.color, width: 3 },
                        marker: { size: 6, color: genData.color },
                        showlegend: i === 0,
                        legendgroup: 'best',
                        hovertemplate: '<b>Gen %{x}</b><br>Best: %{y:.4f}<extra></extra>',
                        customdata: data.generation.slice(startIndex, endIndex + 1).map(g => [g])
                    });

                    // Mean Fitness trace
                    convergenceTraces.push({
                        x: data.generation.slice(startIndex, endIndex + 1),
                        y: data.mean_fitness.slice(startIndex, endIndex + 1),
                        mode: 'lines',
                        name: 'Mean Fitness',
                        line: { color: genData.color, width: 2, dash: 'dash' },
                        opacity: 0.5,
                        showlegend: i === 0,
                        legendgroup: 'mean',
                        hovertemplate: '<b>Gen %{x}</b><br>Mean: %{y:.4f}<extra></extra>',
                        customdata: data.generation.slice(startIndex, endIndex + 1).map(g => [g])
                    });
                }
            }
        }

        // Animar la aparición de las trazas
        await animateConvergencePlot();

        // Asignar eventos de hover DESPUÉS de la animación
        asignarEventosHoverConvergence();

    } catch (error) {
        showModal('error', 'Error', `Error loading convergence: ${error.message}`);
    }
}

// ========== ANIMACIÓN PROGRESIVA DE CONVERGENCIA ==========
async function animateConvergencePlot() {
    return new Promise((resolve) => {
        let currentTraceIndex = 0;

        function addNextTrace() {
            if (currentTraceIndex < convergenceTraces.length) {
                Plotly.addTraces('convergenceDiv', convergenceTraces[currentTraceIndex]);
                currentTraceIndex++;
                setTimeout(addNextTrace, 100); // 100ms entre cada trazo
            } else {
                console.log('✅ Convergence plot animation completed');
                resolve();
            }
        }

        addNextTrace();
    });
}

// ========== EVENTOS DE HOVER EN CONVERGENCIA ==========
function asignarEventosHoverConvergence() {
    if (eventosAsignadosConvergence) {
        console.log("⚠️ Convergence hover events already assigned");
        return;
    }
    eventosAsignadosConvergence = true;

    const convergenceDiv = document.getElementById('convergenceDiv');
    const mainPlot = document.getElementById('main-plot');

    if (!convergenceDiv || !mainPlot) {
        console.error("❌ Plot divs not found");
        return;
    }

    console.log("🎯 Assigning convergence hover events...");

    // Inicializar tamaños por defecto si no existen
    if (!defaultSizes || defaultSizes.length === 0) {
        initializeDefaultSizes();
    }

    // HOVER EN CONVERGENCIA
    convergenceDiv.on('plotly_hover', function (eventData) {
        if (!eventData.points || eventData.points.length === 0) return;

        lastMousePos = { x: eventData.event.pageX, y: eventData.event.pageY };
        clearTimeout(hoverTimeout);

        hoverTimeout = setTimeout(() => {
            if (lastMousePos.x === eventData.event.pageX && lastMousePos.y === eventData.event.pageY) {
                const point = eventData.points[0];

                // Obtener la generación del punto hover
                let hoveredGen;
                if (point.customdata && point.customdata[0] !== undefined) {
                    hoveredGen = point.customdata[0];
                } else if (point.x !== undefined) {
                    hoveredGen = point.x;
                } else {
                    console.warn("⚠️ Could not determine generation from hover");
                    return;
                }

                console.log(`🎯 Hovering over Generation: ${hoveredGen}`);

                // Resaltar puntos de esa generación en el gráfico principal
                highlightGenerationInMainPlot(hoveredGen);
                hoverActivated = true;
            }
        }, 500); // Reducido a 500ms para mejor respuesta
    });

    // MOVIMIENTO DEL MOUSE
    convergenceDiv.on('plotly_relayout', function (event) {
        if (hoverActivated) {
            clearTimeout(hoverTimeout);
            hoverActivated = false;
            restoreMainPlotSizes();
        }
    });

    // UNHOVER EN CONVERGENCIA
    convergenceDiv.on('plotly_unhover', function (event) {
        clearTimeout(hoverTimeout);
        hoverActivated = false;

        hoverTimeout = setTimeout(() => {
            console.log('🔄 2 seconds unhover - restoring sizes');
            restoreMainPlotSizes();
        }, 2000);
    });

    console.log("✅ Convergence hover events assigned successfully");
}

// ========== RESALTAR GENERACIÓN EN GRÁFICO PRINCIPAL ==========
function highlightGenerationInMainPlot(targetGen) {
    const mainPlot = document.getElementById('main-plot');
    if (!mainPlot || !mainPlot.data) {
        console.warn("⚠️ Main plot not available");
        return;
    }

    try {
        const graphData = mainPlot.data;

        console.log(`🔍 Searching for Gen ${targetGen} in ${graphData.length} traces`);

        // 🔥 DETECTAR SI ES 2D O 3D
        const is3DPlot = graphData.length > 0 && graphData[0].type === 'scatter3d';
        console.log(`📊 Plot type: ${is3DPlot ? '3D' : '2D'}`);

        // 🔥 BUSCAR EN TODOS LOS TRACES EL MEJOR INDIVIDUO DE ESA GENERACIÓN
        let bestTraceIndex = -1;
        let bestPointIndex = -1;

        // Primero intentar buscar en traces que contengan "best" en el nombre
        for (let i = 0; i < graphData.length; i++) {
            const trace = graphData[i];

            if (trace.name && /best/i.test(trace.name) && trace.customdata) {
                for (let j = 0; j < trace.customdata.length; j++) {
                    if (trace.customdata[j][0] === targetGen) {
                        bestTraceIndex = i;
                        bestPointIndex = j;
                        console.log(`✨ Found in "Best" trace: ${i}, point ${j}`);
                        break;
                    }
                }
            }
            if (bestTraceIndex !== -1) break;
        }

        // Si no se encuentra en "Best", buscar en cualquier trace que tenga esa generación
        if (bestTraceIndex === -1) {
            console.log(`🔄 Not found in "Best" traces, searching in all traces...`);

            for (let i = 0; i < graphData.length; i++) {
                const trace = graphData[i];

                if (trace.customdata && trace.customdata.length > 0) {
                    for (let j = 0; j < trace.customdata.length; j++) {
                        const gen = trace.customdata[j][0];

                        if (gen === targetGen) {
                            bestTraceIndex = i;
                            bestPointIndex = j;
                            console.log(`✨ Found in trace ${i} ("${trace.name}"), point ${j}, Gen ${gen}`);
                            break;
                        }
                    }
                }

                if (bestTraceIndex !== -1) break;
            }
        }

        if (bestTraceIndex === -1 || bestPointIndex === -1) {
            console.log(`ℹ️ Generation ${targetGen} not found in current view`);
            return;
        }

        // 🎯 CREAR ARRAYS DE TAMAÑOS Y OPACIDADES (COMPATIBLE CON 2D Y 3D)
        for (let i = 0; i < graphData.length; i++) {
            const trace = graphData[i];
            const baseSize = trace.marker.size;
            const numPoints = Array.isArray(trace.x) ? trace.x.length : 1;

            if (i === bestTraceIndex) {
                // 🌟 RESALTAR SOLO EL PUNTO ESPECÍFICO
                const sizes = Array.isArray(baseSize) ? [...baseSize] : Array(numPoints).fill(baseSize);
                const opacities = Array(numPoints).fill(0.2); // Todos difuminados por defecto

                // Resaltar solo el punto encontrado
                const highlightSize = is3DPlot
                    ? (Array.isArray(baseSize) ? baseSize[bestPointIndex] : baseSize) * 4  // ⭐ 3D necesita más contraste
                    : (Array.isArray(baseSize) ? baseSize[bestPointIndex] : baseSize) * 3;

                sizes[bestPointIndex] = highlightSize;
                opacities[bestPointIndex] = 1.0;

                // 🔥 APLICAR ESTILO SEGÚN TIPO DE GRÁFICO
                if (is3DPlot) {
                    Plotly.restyle(mainPlot, {
                        'marker.size': [sizes],
                        'marker.opacity': [opacities],
                        'marker.line.width': [Array(numPoints).fill(0).map((_, idx) => idx === bestPointIndex ? 2 : 0)]
                    }, [i]);
                } else {
                    Plotly.restyle(mainPlot, {
                        'marker.size': [sizes],
                        'marker.opacity': [opacities]
                    }, [i]);
                }

                console.log(`✅ Highlighted point ${bestPointIndex} in trace ${i} (${is3DPlot ? '3D' : '2D'} mode)`);
            } else {
                // Difuminar completamente las otras trazas
                Plotly.restyle(mainPlot, {
                    'marker.opacity': [0.15]
                }, [i]);
            }
        }

    } catch (error) {
        console.error("❌ Error highlighting generation:", error);
        console.error(error.stack);
    }
}

// ========== RESTAURAR TAMAÑOS ORIGINALES ==========
function restoreMainPlotSizes() {
    const mainPlot = document.getElementById('main-plot');
    if (!mainPlot || !mainPlot.data) return;

    try {
        const graphData = mainPlot.data;

        // DETECTAR SI ES 3D
        const is3DPlot = graphData.length > 0 && graphData[0].type === 'scatter3d';
        console.log(`🔄 Restoring sizes for ${is3DPlot ? '3D' : '2D'} plot`);

        // Restaurar opacidad y tamaño original para todas las trazas
        for (let i = 0; i < graphData.length; i++) {
            const trace = graphData[i];

            // Obtener el tamaño base original del marker
            const originalSize = defaultSizes[i] || trace.marker.size;

            // RESTAURAR SEGÚN TIPO DE GRÁFICO
            if (is3DPlot) {
                Plotly.restyle(mainPlot, {
                    'marker.size': [originalSize],
                    'marker.opacity': [0.8],
                    'marker.line.width': [0] // ⭐ Quitar borde en 3D
                }, [i]);
            } else {
                Plotly.restyle(mainPlot, {
                    'marker.size': [originalSize],
                    'marker.opacity': [0.8]
                }, [i]);
            }
        }

        console.log('✅ Main plot sizes restored');
    } catch (error) {
        console.error("❌ Error restoring sizes:", error);
    }
}

// ========== INICIALIZAR TAMAÑOS POR DEFECTO ==========
function initializeDefaultSizes() {
    const mainPlot = document.getElementById('main-plot');
    if (!mainPlot || !mainPlot.data) return;

    defaultSizes = mainPlot.data.map(trace => trace.marker.size || 8);
    console.log('📏 Default sizes initialized:', defaultSizes.length, 'traces');
}

// ========== LIMPIAR EVENTOS AL OCULTAR CONVERGENCIA ==========
function removeConvergenceHoverEvents() {
    const convergenceDiv = document.getElementById('convergenceDiv');
    if (convergenceDiv) {
        convergenceDiv.removeAllListeners('plotly_hover');
        convergenceDiv.removeAllListeners('plotly_unhover');
        convergenceDiv.removeAllListeners('plotly_relayout');
        eventosAsignadosConvergence = false;
        console.log('🧹 Convergence hover events removed');
    }
}

// ========== MODIFICAR handleConvergenceButton PARA USAR NUEVA FUNCIÓN ==========
async function handleConvergenceButton() {
    const convergenceColumn = document.getElementById('convergence-column');
    const convergenceButton = document.getElementById('convergenceButton');

    if (!showConvergence) {
        await loadConvergencePlot();
        showConvergence = true;
        if (convergenceButton) convergenceButton.textContent = t('hideConvergence');
        if (convergenceColumn) convergenceColumn.classList.remove('hidden');
    } else {
        showConvergence = false;
        if (convergenceButton) convergenceButton.textContent = t('addConvergence');
        if (convergenceColumn) convergenceColumn.classList.add('hidden');

        // Limpiar eventos
        removeConvergenceHoverEvents();

        // Limpiar plot
        Plotly.purge('convergenceDiv');
    }
}

// ========== INTERPRETACIÓN CON IA ==========

async function handleInterpretButton() {
    const btn = document.getElementById('interpretButton');
    const status = document.getElementById('interpretStatus');

    if (!btn) return;

    // Verificar que hay datos cargados
    if (!currentVisualizationData) {
        if (typeof showModal === 'function') {
            showModal('warning', 'No Data', 'Please upload a CSV file first before requesting AI interpretation.');
        } else {
            alert('Please upload a CSV file first.');
        }
        return;
    }

    // Estado: loading
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span>⏳</span><span> Analyzing...</span>';
    btn.disabled = true;
    btn.classList.add('opacity-60', 'cursor-not-allowed');

    if (status) {
        status.textContent = 'Sending data to Gemini AI...';
        status.classList.remove('hidden');
    }

    try {
        const response = await fetch('/api/interpret', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                run_id: 'gsgp_' + Date.now(),
                algorithm: 'GSGP',
                dataset: 'Loaded CSV',
                lang: currentLang
            })
        });

        // Verificar si la respuesta es un PDF o JSON
        const contentType = response.headers.get('content-type');

        if (contentType && contentType.includes('application/pdf')) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;

            const disposition = response.headers.get('content-disposition');
            let filename = 'GSGP_Report.pdf';
            if (disposition && disposition.includes('filename=')) {
                filename = disposition.split('filename=')[1].replace(/"/g, '').trim();
            }

            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            if (status) {
                status.textContent = 'Report downloaded successfully!';
                setTimeout(function () { status.classList.add('hidden'); }, 5000);
            }

        } else {
            const result = await response.json();
            const errorMsg = result.error || 'Unknown error occurred';

            if (status) {
                status.textContent = 'Error: ' + errorMsg;
                status.classList.remove('hidden');
            }

            if (typeof showModal === 'function') {
                showModal('error', 'Interpretation Error', errorMsg);
            } else {
                alert('Error: ' + errorMsg);
            }
        }

    } catch (error) {
        console.error('Interpretation error:', error);

        if (status) {
            status.textContent = 'Network error: ' + error.message;
            status.classList.remove('hidden');
        }

        if (typeof showModal === 'function') {
            showModal('error', 'Connection Error', 'Could not connect to the server: ' + error.message);
        } else {
            alert('Connection error: ' + error.message);
        }

    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
        btn.classList.remove('opacity-60', 'cursor-not-allowed');
    }
}

// ========== DESCARGA DE GIF POR GRÁFICA (generado en el servidor) ==========
async function downloadPlotGif(plotDivId, type) {
    // Buscar el botón que fue clickeado para mostrar progreso
    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = '⏳...';
    btn.disabled = true;

    try {
        let url;

        if (type === 'scatter') {
            // Detectar estado actual de la visualización para replicarlo en el GIF
            const rotation = isRotating ? 'true' : 'false';
            const evolution = showEvolution ? 'true' : 'false';
            // Determinar modo efectivo (puede estar en 3D Generation View)
            const effectiveMode = (show3DGenerationView || currentMode === '3D') ? '3D' : '2D';
            // Si está en 3D Generation View, usar generation_number como eje Z
            const genAsZ = show3DGenerationView ? 'true' : 'false';
            url = `/api/gif/scatter?rotation=${rotation}&evolution=${evolution}&mode=${effectiveMode}&gen_as_z=${genAsZ}&lang=${currentLang}`;
        } else if (type === 'convergence') {
            url = '/api/gif/convergence';
        } else {
            throw new Error('Unknown GIF type: ' + type);
        }

        // Descargar GIF generado en el servidor
        const response = await fetch(url);

        if (!response.ok) {
            // Intentar leer error JSON del servidor
            try {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Server error');
            } catch {
                throw new Error('Server error: ' + response.status);
            }
        }

        // Descargar el archivo GIF
        const blob = await response.blob();
        const downloadUrl = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;

        // Obtener nombre del archivo desde el header Content-Disposition
        const disposition = response.headers.get('Content-Disposition');
        let filename = `gsgp_${type}_${currentMode || '2D'}.gif`;
        if (disposition) {
            const match = disposition.match(/filename=(.+)/);
            if (match) filename = match[1];
        }

        a.download = filename;
        a.click();
        URL.revokeObjectURL(downloadUrl);

    } catch (err) {
        console.error('GIF download error:', err);
        showModal('error', 'Error', 'Error generating GIF: ' + err.message);
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

// ========== VISIBILIDAD DEL BOTÓN DE ROTACIÓN ==========
function updateRotateButtonVisibility() {
    const rotateBtn = document.getElementById('rotateButton');
    if (!rotateBtn) return;

    const is3DMode = (currentMode === '3D') || (currentMode === '2D' && show3DGenerationView);

    if (is3DMode) {
        rotateBtn.classList.remove('hidden');
    } else {
        rotateBtn.classList.add('hidden');
        // Si estaba rotando en 3D y se cambió a 2D, detener rotación
        if (isRotating) {
            stopRotation();
        }
    }
}

// ========== DESCARGA DE PNG ==========
async function downloadPlotPng(plotDivId, type) {
    const plotDiv = document.getElementById(plotDivId);
    if (!plotDiv) {
        showModal('error', 'Error', 'Plot not found.');
        return;
    }

    try {
        const imgData = await Plotly.toImage(plotDiv, {
            format: 'png',
            width: plotDiv.offsetWidth * 2,
            height: plotDiv.offsetHeight * 2,
            scale: 2
        });

        const a = document.createElement('a');
        a.href = imgData;
        a.download = `gsgp_${type}_${currentMode || '2D'}_${new Date().toISOString().slice(0, 10)}.png`;
        a.click();
    } catch (err) {
        console.error('PNG download error:', err);
        showModal('error', 'Error', 'Error downloading PNG: ' + err.message);
    }
}
