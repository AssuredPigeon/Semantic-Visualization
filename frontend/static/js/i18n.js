// i18n.js - Internationalization module for GSGP Visualization
// Supports English (en) and Spanish (es)

const translations = {
    en: {
        // Page title
        pageTitle: 'Semantic Visualization',

        // ===== SIDEBAR =====
        vizControls: 'Visualization Controls',
        reductionMethod: 'Reduction Method',
        colorPalette: 'Color Palette',
        status: 'Status',
        tableSelectionMode: 'Table Selection Mode',
        enableHover: 'Enable Hover',
        hideSymbolicModel: 'Hide Symbolic Model',
        changeScale: 'Change Scale',
        resetDefaults: 'Reset to Defaults',
        exitHome: 'Exit to Home',

        // ===== TABS =====
        visualization: 'Visualization',
        focusMode: 'Focus Mode',

        // ===== CONTROLS =====
        controls: 'Controls',
        play: 'Play',
        pause: 'Pause',
        showAll: 'Show All',
        showUpToGen: 'Show up to generation:',
        evolutionBest: 'Evolution of Best',
        solution: 'Solution',
        showEvolution: 'Show Evolution',
        hideEvolution: 'Hide Evolution',
        addConvergence: 'Add Convergence',
        hideConvergence: 'Hide Convergence',
        threeDGenView: '3D Generation View',
        backTo2D: 'Back to 2D View',
        aiInterpret: 'AI Interpret',
        rotate: 'Rotate',
        stopRotate: 'Stop',

        // ===== FOCUS MODE TOOLBAR =====
        focus: 'Focus',
        evolution: 'Evolution',
        threeDView: '3D View',
        convergence: 'Convergence',
        gen: 'Gen',
        exit: 'Exit',

        // ===== CONVERGENCE =====
        fitnessConvergence: 'Fitness Convergence',
        bestFitness: 'Best Fitness',
        meanFitness: 'Mean Fitness',

        // ===== PLOT TITLES =====
        projections2D: '2D Projections',
        projections3D: '3D Projections',
        semanticSpace: 'of Semantic Space',

        // ===== DOWNLOADS =====
        gif: 'GIF',
        png: 'PNG',
        downloadGIF: 'Download animation as GIF',
        downloadPNG: 'Download as PNG',
        downloadConvGIF: 'Download convergence animation as GIF',

        // ===== AI INTERPRETATION =====
        analyzing: 'Analyzing...',
        interpretError: 'Error generating interpretation',
        noDataLoaded: 'No data loaded. Please upload a CSV file first.',

        // ===== MODALS =====
        error: 'Error',
        success: 'Success',
        info: 'Information',
        close: 'Close',

        // ===== LEGEND =====
        legend: 'LEGEND',
        targetValue: 'Target Value',
        initialPopulation: 'Initial Population',
        randomTrees: 'Random Trees',
        bestIndividual: 'Best Individual',

        // ===== MISC =====
        generation: 'Generation',
        component1: 'Component 1',
        component2: 'Component 2',
        component3: 'Component 3',

        // ===== LANGUAGE =====
        language: 'EN',
        switchLang: 'ES',
    },

    es: {
        // Título de la página
        pageTitle: 'Visualización Semántica',

        // ===== BARRA LATERAL =====
        vizControls: 'Controles de Visualización',
        reductionMethod: 'Método de Reducción',
        colorPalette: 'Paleta de Colores',
        status: 'Estado',
        tableSelectionMode: 'Modo de Selección de Tabla',
        enableHover: 'Habilitar Hover',
        hideSymbolicModel: 'Ocultar Modelo Simbólico',
        changeScale: 'Cambiar Escala',
        resetDefaults: 'Restablecer Valores',
        exitHome: 'Salir al Inicio',

        // ===== PESTAÑAS =====
        visualization: 'Visualización',
        focusMode: 'Modo Enfoque',

        // ===== CONTROLES =====
        controls: 'Controles',
        play: 'Reproducir',
        pause: 'Pausar',
        showAll: 'Mostrar Todo',
        showUpToGen: 'Mostrar hasta generación:',
        evolutionBest: 'Evolución de la Mejor',
        solution: 'Solución',
        showEvolution: 'Mostrar Evolución',
        hideEvolution: 'Ocultar Evolución',
        addConvergence: 'Agregar Convergencia',
        hideConvergence: 'Ocultar Convergencia',
        threeDGenView: 'Vista 3D Generacional',
        backTo2D: 'Volver a Vista 2D',
        aiInterpret: 'Interpretar con IA',
        rotate: 'Rotar',
        stopRotate: 'Detener',

        // ===== BARRA MODO ENFOQUE =====
        focus: 'Enfoque',
        evolution: 'Evolución',
        threeDView: 'Vista 3D',
        convergence: 'Convergencia',
        gen: 'Gen',
        exit: 'Salir',

        // ===== CONVERGENCIA =====
        fitnessConvergence: 'Convergencia de Aptitud',
        bestFitness: 'Mejor Aptitud',
        meanFitness: 'Aptitud Promedio',

        // ===== TÍTULOS DE GRÁFICAS =====
        projections2D: 'Proyecciones 2D',
        projections3D: 'Proyecciones 3D',
        semanticSpace: 'del Espacio Semántico',

        // ===== DESCARGAS =====
        gif: 'GIF',
        png: 'PNG',
        downloadGIF: 'Descargar animación como GIF',
        downloadPNG: 'Descargar como PNG',
        downloadConvGIF: 'Descargar animación de convergencia como GIF',

        // ===== INTERPRETACIÓN IA =====
        analyzing: 'Analizando...',
        interpretError: 'Error al generar la interpretación',
        noDataLoaded: 'No hay datos cargados. Sube un archivo CSV primero.',

        // ===== MODALES =====
        error: 'Error',
        success: 'Éxito',
        info: 'Información',
        close: 'Cerrar',

        // ===== LEYENDA =====
        legend: 'LEYENDA',
        targetValue: 'Valor Objetivo',
        initialPopulation: 'Población Inicial',
        randomTrees: 'Árboles Aleatorios',
        bestIndividual: 'Mejor Individuo',

        // ===== MISC =====
        generation: 'Generación',
        component1: 'Componente 1',
        component2: 'Componente 2',
        component3: 'Componente 3',

        // ===== IDIOMA =====
        language: 'ES',
        switchLang: 'EN',
    }
};

// Current language (default: English)
let currentLang = localStorage.getItem('gsgp_lang') || 'en';

/**
 * Get a translation string by key.
 * Falls back to English if key is not found.
 */
function t(key) {
    return (translations[currentLang] && translations[currentLang][key])
        || translations['en'][key]
        || key;
}

/**
 * Set the current language and update all UI elements.
 */
function setLanguage(lang) {
    if (lang !== 'en' && lang !== 'es') return;
    currentLang = lang;
    localStorage.setItem('gsgp_lang', lang);
    applyTranslations();
}

/**
 * Toggle between English and Spanish.
 */
function toggleLanguage() {
    setLanguage(currentLang === 'en' ? 'es' : 'en');
}

/**
 * Apply all translations to the DOM.
 * Uses data-i18n attributes and specific element IDs.
 */
function applyTranslations() {
    // Update page title
    document.title = t('pageTitle');

    // Update html lang attribute
    document.documentElement.lang = currentLang;

    // Update all elements with data-i18n attribute
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (key) {
            el.textContent = t(key);
        }
    });

    // Update all elements with data-i18n-title attribute (tooltips)
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
        const key = el.getAttribute('data-i18n-title');
        if (key) {
            el.title = t(key);
        }
    });

    // Update all elements with data-i18n-placeholder attribute
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (key) {
            el.placeholder = t(key);
        }
    });

    // Update language toggle button
    const langBtn = document.getElementById('langToggleBtn');
    if (langBtn) {
        langBtn.textContent = t('switchLang');
        langBtn.title = currentLang === 'en' ? 'Cambiar a Español' : 'Switch to English';
    }

    // Special case: Evolution button text based on state
    const evoBtn = document.getElementById('evolutionButton');
    if (evoBtn) {
        if (typeof showEvolution !== 'undefined' && showEvolution) {
            evoBtn.innerHTML = t('hideEvolution');
        } else {
            evoBtn.innerHTML = t('evolutionBest') + '<br>' + t('solution');
        }
    }

    // Special case: Convergence button text based on state
    const convBtn = document.getElementById('convergenceButton');
    if (convBtn) {
        const convCol = document.getElementById('convergence-column');
        if (convCol && !convCol.classList.contains('hidden')) {
            convBtn.textContent = t('hideConvergence');
        } else {
            convBtn.textContent = t('addConvergence');
        }
    }

    // Special case: 3D Generation View button
    const genBtn = document.getElementById('toggle3dGenButton');
    if (genBtn) {
        if (typeof show3DGenerationView !== 'undefined' && show3DGenerationView) {
            genBtn.textContent = t('backTo2D');
        } else {
            genBtn.textContent = t('threeDGenView');
        }
    }

    // Special case: Play button
    const playBtn = document.getElementById('playButton');
    if (playBtn) {
        if (typeof isPlaying !== 'undefined' && isPlaying) {
            playBtn.textContent = t('pause');
        } else {
            playBtn.textContent = t('play');
        }
    }

    // Special case: Rotate button
    const rotateBtn = document.getElementById('rotateButton');
    if (rotateBtn) {
        if (typeof isRotating !== 'undefined' && isRotating) {
            rotateBtn.textContent = t('stopRotate');
        } else {
            rotateBtn.textContent = t('rotate');
        }
    }

    // Special case: Focus toolbar buttons
    const focusPlayBtn = document.getElementById('focus-playButton');
    if (focusPlayBtn) {
        const svgIcon = focusPlayBtn.querySelector('svg');
        const svgHTML = svgIcon ? svgIcon.outerHTML : '';
        if (typeof isPlaying !== 'undefined' && isPlaying) {
            focusPlayBtn.innerHTML = svgHTML + t('pause');
        } else {
            focusPlayBtn.innerHTML = svgHTML + t('play');
        }
    }

    // Update plot title if plot is already rendered
    try {
        const plotDiv = document.getElementById('main-plot');
        if (plotDiv && plotDiv._fullLayout) {
            const mode = (typeof currentMode !== 'undefined') ? currentMode : '2D';
            const titleText = mode === '3D'
                ? `${t('projections3D')} ${t('semanticSpace')}`
                : `${t('projections2D')} ${t('semanticSpace')}`;
            Plotly.relayout(plotDiv, { 'title.text': titleText });
        }
    } catch (e) {
        // Plotly not ready yet, skip
    }
    console.log(`Language set to: ${currentLang}`);
}
