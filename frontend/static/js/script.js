document.addEventListener('DOMContentLoaded', () => {
    initializeTabs();
    initializeVisualization();
    initializeColumnCustomization();
    initializeVisualizationControls();
    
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
            const targetTab = e.target.dataset.maintab;
            switchMainTab(targetTab);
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
}

// NUEVA FUNCIÓN: Inicializar controles de visualización
function initializeVisualizationControls() {
    // Reduction Method slider
    const reductionSlider = document.getElementById('reduction-method');
    const reductionLabel = document.getElementById('m-reduction');
    
    if (reductionSlider && reductionLabel) {
        // Mapeo de valores del slider a métodos
        const methods = ['none', 'pca', 'tsne', 'umap', 'kernelpca'];
        const methodLabels = ['None', 'PCA', 't-SNE', 'UMAP', 'KernelPCA'];
        
        let isProcessing = false; // Prevenir llamadas múltiples
        
        // Actualizar label cuando cambia el slider
        reductionSlider.addEventListener('input', (e) => {
            const value = parseInt(e.target.value);
            reductionLabel.textContent = methodLabels[value];
        });
        
        // Aplicar el método cuando se suelta el slider
        reductionSlider.addEventListener('change', async (e) => {
            if (isProcessing) {
                console.log('Already processing, skipping...');
                return;
            }
            
            isProcessing = true;
            const value = parseInt(e.target.value);
            const method = methods[value];
            
            try {
                await handleReductionMethodChange(method);
            } catch (error) {
                console.error('Error in change handler:', error);
            } finally {
                isProcessing = false;
            }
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
    
    // Toggle Animation button
    const toggleAnimationBtn = document.getElementById('toggle-animation');
    if (toggleAnimationBtn) {
        toggleAnimationBtn.addEventListener('click', handlePlayButton);
    }
    
    // Toggle Evolution button
    const toggleEvolutionBtn = document.getElementById('toggle-evolution');
    if (toggleEvolutionBtn) {
        toggleEvolutionBtn.addEventListener('click', handleEvolutionButton);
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
    console.log('Scale changed:', value);
    // TODO: Implementar lógica de escala en los puntos del gráfico
}

function resetToDefaults() {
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
    if (scaleSlider) scaleSlider.value = 50;
    
    // Re-renderizar todo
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
    
    showModal('success', 'Reset Complete', 'All settings have been reset to default values.');
}


// Variables globales
let currentVisualizationData = null;
let currentMode = null;
let maxGeneration = 0;
let isPlaying = false;
let currentFrame = 0;
let animationInterval = null;
let showEvolution = false;
let showConvergence = false;
let evolutionTrace = null;
let markerScale = 1.0;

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
        evolutionButton.addEventListener('click', handleEvolutionButton);
    }
    
    if (convergenceButton) {
        convergenceButton.addEventListener('click', handleConvergenceButton);
    }
    
    if (reductionMethodSelect) {
        reductionMethodSelect.addEventListener('change', handleReductionMethodChange);
    }
    
    if (colorBySelect) {
        colorBySelect.addEventListener('change', handleColormapChange);
    }
    
    if (modal) {
        modal.addEventListener('click', function(e) {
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
        
        // Drag over
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('border-indigo-500', 'bg-indigo-500/10');
            uploadArea.classList.remove('border-indigo-500/30');
        });
        
        // Drag leave
        uploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            e.stopPropagation();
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
                fileInput.files = files;
                handleFileSelect({ target: { files: files } });
            }
        });
    }
}

// ========== SISTEMA DE PERSONALIZACIÓN DE COLUMNAS ==========

let colsActive = [6, 7, 8, 9, 10, 11, 12, 13]; // IsBest, Training, NormTrain, Validation, NormValid, Size, NormSize, Expression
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
if (savedConfig) {
    try {
        colsActive = JSON.parse(savedConfig);
        console.log('Configuración recuperada:', colsActive);
    } catch (e) {
        console.error('Error al recuperar configuración:', e);
    }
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
    
    // Generar tabla
    generateCustomizationTable();
    
    // Mostrar modal
    overlay.classList.remove('hidden');
    popup.classList.remove('hidden');
    
    // Event listeners
    document.getElementById('close-customization').addEventListener('click', closeCustomizationPopup);
    document.getElementById('confirm-columns').addEventListener('click', confirmColumnSelection);
    document.getElementById('toggle-all-columns').addEventListener('click', toggleAllColumns);
}

function closeCustomizationPopup() {
    const overlay = document.getElementById('customization-overlay');
    const popup = document.getElementById('customization-popup');
    
    overlay.classList.add('hidden');
    popup.classList.add('hidden');
}

function generateCustomizationTable() {
    const tbody = document.getElementById('customization-table-body');
    tbody.innerHTML = '';
    
    for (let i = 6; i <= 13; i++) {
        const tr = document.createElement('tr');
        tr.className = 'border-b border-gray-700 hover:bg-gray-700/50 transition-colors';
        
        // Celda de nombre (clickeable)
        const td1 = document.createElement('td');
        td1.textContent = nameRows[i - 6];
        td1.className = 'py-4 px-4 cursor-pointer hover:text-indigo-400 transition-colors text-base';
        
        if (colsActive[i - 6] === 0) {
            td1.classList.add('opacity-40', 'text-gray-400');
        } else {
            td1.classList.add('font-semibold', 'text-white');
        }
        
        td1.dataset.row = i;
        td1.addEventListener('click', function() {
            toggleColumnState(this);
        });
        
        // Celda de estado
        const td2 = document.createElement('td');
        td2.className = 'text-center py-4 px-4';
        td2.dataset.index = i;
        td2.id = `cell-${i}`;
        
        if (colsActive[i - 6] === 0) {
            td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
        } else {
            td2.innerHTML = `<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">${colsActive[i - 6]}</span>`;
        }
        
        tr.appendChild(td1);
        tr.appendChild(td2);
        tbody.appendChild(tr);
    }
}

function toggleColumnState(element) {
    const row = element.dataset.row;
    const td2 = document.getElementById(`cell-${row}`);
    const index = row - 6;
    
    if (colsActive[index] === 0) {
        // Activar
        element.classList.remove('opacity-40', 'text-gray-400');
        element.classList.add('font-semibold', 'text-white');
    } else {
        // Desactivar
        colsActive[index] = 0;
        element.classList.add('opacity-40', 'text-gray-400');
        element.classList.remove('font-semibold', 'text-white');
        td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
    }
    
    renumberColumns();
}

function renumberColumns() {
    let count = 6;
    for (let i = 6; i <= 13; i++) {
        const td = document.querySelector(`td[data-row="${i}"]`);
        const td2 = document.getElementById(`cell-${i}`);
        const index = i - 6;
        
        if (colsActive[index] !== 0) {
            colsActive[index] = count;
            td2.innerHTML = `<span class="inline-flex items-center justify-center w-10 h-10 bg-green-500 text-white font-bold rounded-full text-lg">${count}</span>`;
            count++;
        }
    }
    
    console.log("Columnas activas:", colsActive);
}

let toggleAllState = true;

function toggleAllColumns() {
    for (let i = 6; i <= 13; i++) {
        const td = document.querySelector(`td[data-row="${i}"]`);
        const td2 = document.getElementById(`cell-${i}`);
        const index = i - 6;
        
        if (toggleAllState) {
            // Activar todas
            td.classList.remove('opacity-40', 'text-gray-400');
            td.classList.add('font-semibold', 'text-white');
        } else {
            // Desactivar todas
            colsActive[index] = 0;
            td.classList.add('opacity-40', 'text-gray-400');
            td.classList.remove('font-semibold', 'text-white');
            td2.innerHTML = '<span class="text-red-500 font-bold text-2xl">✖</span>';
        }
    }
    
    toggleAllState = !toggleAllState;
    renumberColumns();
}

function confirmColumnSelection() {
    console.log("Configuración confirmada:", colsActive);
    closeCustomizationPopup();
    
    // Guardar en localStorage que ya customizó
    localStorage.setItem('hasCustomized', 'true');
    localStorage.setItem('colsActive', JSON.stringify(colsActive));
    
    showModal('success', 'Configuration Saved', 
        `Column configuration has been saved successfully.\nActive columns: ${colsActive.filter(c => c !== 0).length}`);
}

// ========== VALIDACIÓN AL SUBIR ARCHIVO ==========

async function validateColumnsBeforeUpload(file, totalColumns) {
    const outOfRange = colsActive.filter(i => i !== 0 && i >= totalColumns);
    
    if (outOfRange.length > 0) {
        const response = await showCustomConfirmModal(
            `⚠️ Warning: The following active columns are outside the allowed range (0 - ${totalColumns - 1}): ${outOfRange.join(', ')}.\n\nClick "OK" to continue at your own risk (invalid columns will be skipped), or "Cancel" to abort.`,
            ['OK', 'Cancel']
        );
        
        if (response === 'OK') {
            // Desactivar columnas inválidas
            for (let i = 0; i < colsActive.length; i++) {
                if (colsActive[i] !== 0 && colsActive[i] >= totalColumns) {
                    colsActive[i] = 0;
                }
            }
            return true;
        } else {
            return false;
        }
    }
    
    const activeColumns = colsActive.filter(i => i !== 0).length;
    const theoreticalColumns = totalColumns - 6;
    
    if (activeColumns < theoreticalColumns) {
        const response = await showCustomConfirmModal(
            "⚠️ Some columns are not activated. What do you want to do?",
            ['Activate all extra columns', 'Use only selected columns', 'Cancel']
        );
        
        if (response === 'Activate all extra columns') {
            for (let i = 6; i < totalColumns; i++) {
                colsActive[i - 6] = i;
            }
            return true;
        } else if (response === 'Use only selected columns') {
            return true;
        } else {
            return false;
        }
    }
    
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
                        <button class="flex-1 px-4 py-2 rounded-lg font-semibold transition-all duration-300 ${
                            btn === 'Cancel' 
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
            item.addEventListener('click', function() {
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
        showModal('error', 'Archivo demasiado grande', 'El archivo excede el límite de 50MB.');
        return;
    }

    if (!file.name.endsWith('.csv')) {
        showModal('error', 'Formato no válido', 'Por favor, sube un archivo CSV.');
        return;
    }

    // Leer el archivo para contar columnas
    const text = await file.text();
    const firstLine = text.split('\n')[0];
    const totalColumns = firstLine.split(',').length;
    
    console.log(`CSV tiene ${totalColumns} columnas`);

    // Guardar archivo y columnas para usar después
    pendingFile = file;
    pendingTotalColumns = totalColumns;

    // **NUEVA LÓGICA: Verificar si ya customizó**
    const hasCustomized = colsActive.some(col => col !== 0);
    
    if (!hasCustomized) {
        // Si no ha customizado, mostrar el modal
        const response = await showCustomConfirmModal(
            "⚠️ You haven't customized the columns yet. What do you want to do?",
            ['Activate all columns', 'Customize now', 'Cancel']
        );
        
        if (response === 'Activate all columns') {
            // Activar todas las columnas automáticamente
            for (let i = 6; i < totalColumns; i++) {
                colsActive[i - 6] = i;
            }
            // Procesar archivo inmediatamente
            await processAndUploadFile();
        } else if (response === 'Customize now') {
            // Abrir el modal de customización
            openCustomizationPopup();
            return; // El proceso continuará en confirmColumnSelection
        } else {
            // Limpiar archivo pendiente
            pendingFile = null;
            pendingTotalColumns = 0;
            return; // Usuario canceló
        }
    } else {
        // Ya tiene configuración, procesar directamente
        await processAndUploadFile();
    }
}

// Nueva función para procesar y subir el archivo
async function processAndUploadFile() {
    if (!pendingFile) return;

    const file = pendingFile;
    const totalColumns = pendingTotalColumns;

    // Validar configuración de columnas
    const isValid = await validateColumnsBeforeUpload(file, totalColumns);
    
    if (!isValid) {
        pendingFile = null;
        pendingTotalColumns = 0;
        return; // Usuario canceló
    }

    // Continuar con la carga normal
    const formData = new FormData();
    formData.append("file", file);
    formData.append("colsActive", JSON.stringify(colsActive));

    try {
        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) {
            validationMessage.textContent = 'Procesando archivo...';
            validationMessage.style.display = 'block';
        }

        const uploadResponse = await fetch("/upload", {
            method: "POST",
            body: formData
        });
        
        const uploadResult = await uploadResponse.json();

        if (!uploadResult.success) {
            showModal('error', 'Error de carga', uploadResult.error);
            if (validationMessage) validationMessage.style.display = 'none';
            pendingFile = null;
            pendingTotalColumns = 0;
            return;
        }

        currentMode = uploadResult.mode;
        maxGeneration = uploadResult.generations;

        // Limpiar archivo pendiente
        pendingFile = null;
        pendingTotalColumns = 0;

        if (validationMessage) validationMessage.style.display = 'none';

        // Mostrar mensaje y redirigir
        await showModal('success', 'Archivo cargado', 
            `Archivo procesado correctamente.\nModo: ${currentMode}\nGeneraciones: ${maxGeneration}\nIndividuos: ${uploadResult.individuals}`);

        // Redirigir inmediatamente después de cerrar el modal
        window.location.href = '/visualization';

    } catch (error) {
        showModal('error', 'Error', `Error al procesar: ${error.message}`);
        pendingFile = null;
        pendingTotalColumns = 0;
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
    
    console.log('Plotting generations:', Object.keys(generations).length);

    let traces = [];

    for (const [genKey, genData] of Object.entries(generations)) {
        if (tableSelectionMode && !selectedLegendItems.has(genKey)) {
            continue;
        }
        
        const points = genData.points;
        if (points.length === 0) continue;

        let markerSymbol = 'circle';
        let markerSize = 8;
        let markerColor = genData.color;
        
        if (/target/i.test(genKey)) {
            markerSymbol = 'x';
            markerSize = 12;
            markerColor = '#10b981';
        } else if (/initial|gen\s*0$/i.test(genKey)) {
            markerSymbol = 'triangle-up';
            markerSize = 10;
            markerColor = '#3b82f6';
        } else if (/random/i.test(genKey)) {
            markerSymbol = 'triangle-down';
            markerSize = 10;
            markerColor = '#a855f7';
        } else if (/best/i.test(genKey)) {
            markerSymbol = 'star';
            markerSize = 12;
            markerColor = '#ef4444';
        }

        const trace = {
            x: points.map(p => p.x),
            y: points.map(p => p.y),
            mode: "markers",
            name: genKey,
            marker: {
                size: markerSize,
                color: markerColor,
                symbol: markerSymbol,
                opacity: 0.8
            },
            text: points.map(p => generateHoverText(p, genKey)),
            hoverinfo: 'text',
            showlegend: false,
            // AGREGAR ESTO PARA CONTROLAR EL HOVER
            hoverlabel: {
                bgcolor: 'rgba(0, 0, 0, 0.9)',
                bordercolor: markerColor,
                font: {
                    family: 'monospace', // Fuente monoespaciada para alineación
                    size: 12,
                    color: 'white'
                },
                align: 'left', // Alinear texto a la izquierda
                namelength: -1 // Mostrar nombre completo
            }
        };

        if (mode === '3D') {
            trace.z = points.map(p => p.z || 0);
            trace.type = "scatter3d";
        } else {
            trace.type = "scatter";
        }

        traces.push(trace);
    }

    if (showEvolution && evolutionTrace) {
        traces.push({...evolutionTrace, showlegend: false});
    }

    const layout = {
        title: {
            text: `${mode} Projections of Semantic Space`,
            font: { size: 20, color: 'white', family: 'Arial' }
        },
        paper_bgcolor: 'rgba(15,20,25,1)',
        plot_bgcolor: 'rgba(15,20,25,1)',
        font: { color: 'white' },
        hovermode: 'closest',
        showlegend: false,
        margin: { l: 60, r: 20, t: 60, b: 50 },
        // CONFIGURACIÓN GLOBAL DEL HOVER
        hoverlabel: {
            bgcolor: 'rgba(0, 0, 0, 0.9)',
            bordercolor: 'white',
            font: {
                family: 'monospace',
                size: 12,
                color: 'white'
            }
        }
    };

    if (mode === '3D') {
        layout.scene = {
            xaxis: { 
                title: 'Component 1', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            yaxis: { 
                title: 'Component 2', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            zaxis: { 
                title: 'Component 3', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            bgcolor: 'rgba(15,20,25,1)'
        };
    } else {
        layout.xaxis = {
            title: 'Component 1',
            gridcolor: 'rgba(255,255,255,0.1)',
            color: 'white',
            zerolinecolor: 'rgba(255,255,255,0.2)'
        };
        layout.yaxis = {
            title: 'Component 2',
            gridcolor: 'rgba(255,255,255,0.1)',
            color: 'white',
            zerolinecolor: 'rgba(255,255,255,0.2)'
        };
    }

    const plotDiv = document.getElementById('main-plot');
    if (plotDiv) {
        const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
            displaylogo: false
        };
        Plotly.newPlot(plotDiv, traces, layout, config);
        
        console.log('Plot rendered successfully');
    } else {
        console.error('Plot div not found: main-plot');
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

            // DETERMINAR SÍMBOLO Y TAMAÑO SEGÚN EL TIPO
            let markerSymbol = 'circle';
            let markerSize = 8;
            let markerColor = genData.color;
            
            if (/target/i.test(genKey)) {
                markerSymbol = 'x';
                markerSize = 12;
                markerColor = '#10b981';
            } else if (/initial|gen\s*0$/i.test(genKey)) {
                markerSymbol = 'triangle-up';
                markerSize = 10;
                markerColor = '#3b82f6';
            } else if (/random/i.test(genKey)) {
                markerSymbol = 'triangle-down';
                markerSize = 10;
                markerColor = '#a855f7';
            } else if (/best/i.test(genKey)) {
                markerSymbol = 'star';
                markerSize = 12;
                markerColor = '#ef4444';
            }

            const trace = {
                x: points.map(p => p.x),
                y: points.map(p => p.y),
                mode: "markers",
                name: genKey,
                marker: {
                    size: markerSize,
                    color: markerColor,
                    symbol: markerSymbol,
                    opacity: 0.8
                },
            text: points.map(p => generateHoverText(p, genKey)),
            hoverinfo: 'text',
                showlegend: false
            };

            if (mode === '3D') {
                trace.z = points.map(p => p.z || 0);
                trace.type = "scatter3d";
            } else {
                trace.type = "scatter";
            }

            traces.push(trace);
        }
    }
    
    if (showEvolution && evolutionTrace) {
        const filteredEvolutionTrace = filterEvolutionTraceToGen(evolutionTrace, targetGen);
        if (filteredEvolutionTrace) {
            traces.push({...filteredEvolutionTrace, showlegend: false});
        }
    }

    const layout = {
        title: {
            text: `${mode} Projections (Gen ${targetGen})`,
            font: { size: 20, color: 'white', family: 'Arial' }
        },
        paper_bgcolor: 'rgba(15,20,25,1)',
        plot_bgcolor: 'rgba(15,20,25,1)',
        font: { color: 'white' },
        hovermode: 'closest',
        showlegend: false,
        margin: { l: 60, r: 20, t: 60, b: 50 }
    };

    if (mode === '3D') {
        layout.scene = {
            xaxis: { 
                title: 'Component 1', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            yaxis: { 
                title: 'Component 2', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            zaxis: { 
                title: 'Component 3', 
                gridcolor: 'rgba(255,255,255,0.1)',
                backgroundcolor: 'rgba(30,30,30,0.5)'
            },
            bgcolor: 'rgba(15,20,25,1)'
        };
    } else {
        layout.xaxis = {
            title: 'Component 1',
            gridcolor: 'rgba(255,255,255,0.1)',
            color: 'white'
        };
        layout.yaxis = {
            title: 'Component 2',
            gridcolor: 'rgba(255,255,255,0.1)',
            color: 'white'
        };
    }

    const plotDiv = document.getElementById('main-plot');
    if (plotDiv) {
        Plotly.react(plotDiv, traces, layout);
        
    }
}

// ========== EVOLUCIÓN - FUNCIONES AUXILIARES ==========
async function loadEvolutionTrace() {
    try {
        const response = await fetch('/api/evolution');
        const result = await response.json();

        if (!result.success) {
            showModal('error', 'Error', 'No evolution data available');
            showEvolution = false;
            return;
        }

        const data = result.evolution_data;
        const mode = currentMode;

        if (mode === '3D') {
            evolutionTrace = {
                x: data.x,
                y: data.y,
                z: data.z || [],
                mode: 'markers+lines',
                type: 'scatter3d',
                name: 'Evolution',
                marker: { size: 5, color: 'black' },
                line: { color: 'black', width: 2 },
                text: data.text,
                hoverinfo: 'text',
                hoverlabel: {
                    bgcolor: 'rgba(0,0,0,0.9)',
                    bordercolor: 'black',
                    font: { color: 'white', size: 12, family: 'Arial' }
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
                marker: { size: 10, color: 'black' },
                line: { color: 'black', width: 2 },
                text: data.text,
                hoverinfo: 'text',
                hoverlabel: {
                    bgcolor: 'rgba(0,0,0,0.9)',
                    bordercolor: 'black',
                    font: { color: 'white', size: 12, family: 'Arial' }
                },
                showlegend: false
            };
        }

        plotAllGenerations(currentVisualizationData);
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
        isPlaying = false;
        if (playButton) {
            playButton.textContent = 'Play';
            // Remover clase verde y agregar clase indigo
            playButton.classList.remove('bg-green-600', 'hover:bg-green-700');
            playButton.classList.add('bg-gradient-to-r', 'from-indigo-600', 'to-indigo-700', 'hover:from-indigo-700', 'hover:to-indigo-800');
        }
        console.log('Animation paused');
    } else {
        // Reproducir
        isPlaying = true;
        if (playButton) {
            playButton.textContent = 'Pause';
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
                isPlaying = false;
                if (playButton) {
                    playButton.textContent = 'Play';
                    playButton.classList.remove('bg-green-600', 'hover:bg-green-700');
                    playButton.classList.add('bg-gradient-to-r', 'from-indigo-600', 'to-indigo-700', 'hover:from-indigo-700', 'hover:to-indigo-800');
                }
                console.log('Animation completed');
                return;
            }
            
            currentFrame+=10;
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
        isPlaying = false;
        if (playButton) playButton.textContent = 'Play';
    }
    
    if (range && span) {
        range.value = maxGeneration;
        span.textContent = maxGeneration;
    }
    currentFrame = maxGeneration;
    plotAllGenerations(currentVisualizationData);
}

async function handleEvolutionButton() {
    if (!currentVisualizationData) {
        showModal('error', 'Error', 'No data loaded');
        return;
    }
    
    try {
        showEvolution = !showEvolution;
        
        if (showEvolution) {
            this.textContent = 'Hide Evolution';
            await loadEvolutionTrace();
        } else {
            this.textContent = 'Evolution of Best\nSolution';
            evolutionTrace = null;
            
            const range = document.getElementById("myRange");
            const currentSliderValue = range ? parseInt(range.value) : maxGeneration;

            if (currentSliderValue >= maxGeneration) {
                plotAllGenerations(currentVisualizationData);
            } else {
                updateVisualizationToGeneration(currentSliderValue);
            }
        }
    } catch (error) {
        showModal('error', 'Error', `Error loading evolution: ${error.message}`);
    }
}

async function handleConvergenceButton() {
    const convergenceColumn = document.getElementById('convergence-column');
    
    if (!showConvergence) {
        await loadConvergencePlot();
        showConvergence = true;
        this.textContent = 'Hide Convergence';
        if (convergenceColumn) convergenceColumn.classList.remove('hidden');
    } else {
        showConvergence = false;
        this.textContent = 'Add Convergence';
        if (convergenceColumn) convergenceColumn.classList.add('hidden');
    }
}

async function handleReductionMethodChange(method) {
    console.log('\n' + '='.repeat(60));
    console.log('🔧 HANDLE REDUCTION METHOD CHANGE');
    console.log('='.repeat(60));
    console.log('Method requested:', method);
    
    if (!currentVisualizationData) {
        console.warn('⚠️ No data available yet');
        showModal('error', 'No Data', 'Please upload a CSV file first.');
        return;
    }

    try {
        // Mostrar mensaje de carga
        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) {
            validationMessage.textContent = method === 'none' ? 
                'Restoring original data...' : 
                `Applying ${method.toUpperCase()}...`;
            validationMessage.style.display = 'block';
        }

        // Guardar posición del slider
        const range = document.getElementById("myRange");
        const savedSliderValue = range ? parseInt(range.value) : maxGeneration;
        console.log('Current slider value:', savedSliderValue);

        // Obtener colormap
        const colorPaletteSelect = document.getElementById('color-palette');
        const colormap = colorPaletteSelect ? colorPaletteSelect.value : 'spectrum';
        
        // Preparar payload
        const payload = { 
            method: method, 
            n_components: currentMode === '3D' ? 3 : 2,
            colormap: colormap
        };
        
        console.log('📦 Payload to send:', JSON.stringify(payload, null, 2));
        console.log('Current mode:', currentMode);
        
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
        console.log('Response status:', response.status, response.statusText);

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

        // Mostrar mensaje de éxito
        const successMessage = method === 'none' ? 
            'Showing original CSV data' : 
            `${method.toUpperCase()} applied successfully`;
        
        showModal('success', 
                 method === 'none' ? 'Data Restored' : 'Method Applied', 
                 successMessage);
        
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
            errorMessage = 'Server connection lost. Please check:\n1. Server is running\n2. No firewall blocking\n3. Check server console for errors';
        } else {
            errorMessage = error.message;
        }
        
        showModal('error', 'Error', errorMessage);
        
        const validationMessage = document.getElementById('validationMessage');
        if (validationMessage) validationMessage.style.display = 'none';
        
        // Revertir slider a None
        const reductionSlider = document.getElementById('reduction-method');
        const reductionLabel = document.getElementById('m-reduction');
        if (reductionSlider && reductionLabel) {
            reductionSlider.value = 0;
            reductionLabel.textContent = 'None';
        }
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

async function loadConvergencePlot() {
    try {
        const response = await fetch('/api/convergence');
        const result = await response.json();

        if (!result.success) {
            showModal('error', 'Error', 'No convergence data available');
            return;
        }

        const data = result.convergence_data;

        const traces = [
            {
                x: data.generation,
                y: data.best_fitness,
                mode: 'lines+markers',
                name: 'Best Fitness',
                line: { color: '#10b981', width: 3 },
                marker: { size: 6 }
            },
            {
                x: data.generation,
                y: data.mean_fitness,
                mode: 'lines',
                name: 'Mean Fitness',
                line: { color: '#818cf8', width: 2, dash: 'dash' },
                opacity: 0.6
            }
        ];

        const layout = {
            title: {
                text: 'Fitness Convergence',
                font: { size: 20, color: 'white' }
            },
            xaxis: {
                title: 'Generation',
                gridcolor: 'rgba(255,255,255,0.1)',
                color: 'white'
            },
            yaxis: {
                title: 'Fitness',
                gridcolor: 'rgba(255,255,255,0.1)',
                color: 'white'
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: 'white' },
            margin: { l: 50, r: 50, t: 60, b: 50 }
        };

        Plotly.newPlot('convergenceDiv', traces, layout);

    } catch (error) {
        showModal('error', 'Error', `Error loading convergence: ${error.message}`);
    }
}
