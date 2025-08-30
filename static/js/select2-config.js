/**
 * Configuración global de Select2 para KlinexIA
 * Mejora todos los elementos select del sistema con búsqueda y filtrado
 */

$(document).ready(function() {
    // Configuración por defecto de Select2
    $.fn.select2.defaults.set('theme', 'bootstrap-5');
    $.fn.select2.defaults.set('width', '100%');
    $.fn.select2.defaults.set('allowClear', true);
    
    // Configuración de idioma en español
    const select2Spanish = {
        errorLoading: function () {
            return 'No se pudieron cargar los resultados';
        },
        inputTooLong: function (args) {
            var overChars = args.input.length - args.maximum;
            var message = 'Por favor, elimine ' + overChars + ' caracter';
            if (overChars != 1) {
                message += 'es';
            }
            return message;
        },
        inputTooShort: function (args) {
            var remainingChars = args.minimum - args.input.length;
            var message = 'Por favor, introduzca ' + remainingChars + ' o más caracteres';
            return message;
        },
        loadingMore: function () {
            return 'Cargando más resultados…';
        },
        maximumSelected: function (args) {
            var message = 'Solo puede seleccionar ' + args.maximum + ' elemento';
            if (args.maximum != 1) {
                message += 's';
            }
            return message;
        },
        noResults: function () {
            return 'No se encontraron resultados';
        },
        searching: function () {
            return 'Buscando…';
        },
        removeAllItems: function () {
            return 'Eliminar todos los elementos';
        }
    };

    // Aplicar Select2 a todos los selects con clase específica
    $('.select2-enabled').select2({
        language: select2Spanish,
        placeholder: 'Seleccione una opción...',
        allowClear: true
    });

    // Configuración específica para selects de mascotas
    $('.select2-pet').select2({
        language: select2Spanish,
        placeholder: 'Buscar mascota...',
        allowClear: true,
        templateResult: formatPetOption,
        templateSelection: formatPetSelection
    });

    // Configuración específica para selects de veterinarios
    $('.select2-veterinarian').select2({
        language: select2Spanish,
        placeholder: 'Buscar veterinario...',
        allowClear: true,
        templateResult: formatVeterinarianOption,
        templateSelection: formatVeterinarianSelection
    });

    // Configuración específica para selects de propietarios
    $('.select2-owner').select2({
        language: select2Spanish,
        placeholder: 'Buscar propietario...',
        allowClear: true,
        templateResult: formatOwnerOption,
        templateSelection: formatOwnerSelection
    });

    // Configuración específica para selects de clínicas
    $('.select2-clinic').select2({
        language: select2Spanish,
        placeholder: 'Seleccionar clínica...',
        allowClear: true
    });

    // Configuración específica para selects de especies
    $('.select2-species').select2({
        language: select2Spanish,
        placeholder: 'Seleccionar especie...',
        allowClear: true
    });

    // Configuración específica para selects de parámetros de signos vitales
    $('.select2-vital-parameter').select2({
        language: select2Spanish,
        placeholder: 'Buscar parámetro...',
        allowClear: true,
        templateResult: formatVitalParameterOption
    });

    // Auto-inicializar Select2 en selects que se agreguen dinámicamente
    $(document).on('DOMNodeInserted', function(e) {
        if ($(e.target).is('select') || $(e.target).find('select').length) {
            initializeDynamicSelects($(e.target));
        }
    });

    // Inicializar selects en modales cuando se abren
    $('.modal').on('shown.bs.modal', function() {
        $(this).find('select:not(.select2-hidden-accessible)').each(function() {
            initializeSelect($(this));
        });
    });
});

/**
 * Inicializar Select2 en un elemento específico
 */
function initializeSelect($select) {
    if ($select.hasClass('select2-hidden-accessible')) {
        return; // Ya está inicializado
    }

    let config = {
        language: {
            errorLoading: function () { return 'No se pudieron cargar los resultados'; },
            inputTooLong: function (args) {
                var overChars = args.input.length - args.maximum;
                return 'Por favor, elimine ' + overChars + ' caracter' + (overChars != 1 ? 'es' : '');
            },
            inputTooShort: function (args) {
                var remainingChars = args.minimum - args.input.length;
                return 'Por favor, introduzca ' + remainingChars + ' o más caracteres';
            },
            loadingMore: function () { return 'Cargando más resultados…'; },
            maximumSelected: function (args) {
                return 'Solo puede seleccionar ' + args.maximum + ' elemento' + (args.maximum != 1 ? 's' : '');
            },
            noResults: function () { return 'No se encontraron resultados'; },
            searching: function () { return 'Buscando…'; },
            removeAllItems: function () { return 'Eliminar todos los elementos'; }
        },
        theme: 'bootstrap-5',
        width: '100%',
        allowClear: true,
        placeholder: 'Seleccione una opción...'
    };

    // Configuraciones específicas según clases
    if ($select.hasClass('select2-pet')) {
        config.placeholder = 'Buscar mascota...';
        config.templateResult = formatPetOption;
        config.templateSelection = formatPetSelection;
    } else if ($select.hasClass('select2-veterinarian')) {
        config.placeholder = 'Buscar veterinario...';
        config.templateResult = formatVeterinarianOption;
        config.templateSelection = formatVeterinarianSelection;
    } else if ($select.hasClass('select2-owner')) {
        config.placeholder = 'Buscar propietario...';
        config.templateResult = formatOwnerOption;
        config.templateSelection = formatOwnerSelection;
    } else if ($select.hasClass('select2-clinic')) {
        config.placeholder = 'Seleccionar clínica...';
    } else if ($select.hasClass('select2-species')) {
        config.placeholder = 'Seleccionar especie...';
    } else if ($select.hasClass('select2-vital-parameter')) {
        config.placeholder = 'Buscar parámetro...';
        config.templateResult = formatVitalParameterOption;
    }

    $select.select2(config);
}

/**
 * Inicializar selects dinámicos
 */
function initializeDynamicSelects($container) {
    $container.find('select:not(.select2-hidden-accessible)').each(function() {
        initializeSelect($(this));
    });
}

/**
 * Formatear opciones de mascotas
 */
function formatPetOption(option) {
    if (!option.id) {
        return option.text;
    }

    const $option = $(option.element);
    const ownerRut = $option.data('owner-rut');
    const species = $option.data('species');
    const breed = $option.data('breed');

    if (ownerRut || species) {
        return $(`
            <div class="select2-pet-option">
                <div class="pet-name">${option.text}</div>
                <div class="pet-details">
                    ${species ? `<span class="species">${species}</span>` : ''}
                    ${breed ? `<span class="breed"> - ${breed}</span>` : ''}
                    ${ownerRut ? `<span class="owner-rut"> (Propietario: ${ownerRut})</span>` : ''}
                </div>
            </div>
        `);
    }

    return option.text;
}

/**
 * Formatear selección de mascotas
 */
function formatPetSelection(option) {
    return option.text;
}

/**
 * Formatear opciones de veterinarios
 */
function formatVeterinarianOption(option) {
    if (!option.id) {
        return option.text;
    }

    const $option = $(option.element);
    const specialty = $option.data('specialty');
    const clinic = $option.data('clinic');

    if (specialty || clinic) {
        return $(`
            <div class="select2-vet-option">
                <div class="vet-name">${option.text}</div>
                <div class="vet-details">
                    ${specialty ? `<span class="specialty">${specialty}</span>` : ''}
                    ${clinic ? `<span class="clinic"> - ${clinic}</span>` : ''}
                </div>
            </div>
        `);
    }

    return option.text;
}

/**
 * Formatear selección de veterinarios
 */
function formatVeterinarianSelection(option) {
    return option.text;
}

/**
 * Formatear opciones de propietarios
 */
function formatOwnerOption(option) {
    if (!option.id) {
        return option.text;
    }

    const $option = $(option.element);
    const rut = $option.data('rut');
    const phone = $option.data('phone');

    if (rut || phone) {
        return $(`
            <div class="select2-owner-option">
                <div class="owner-name">${option.text}</div>
                <div class="owner-details">
                    ${rut ? `<span class="rut">RUT: ${rut}</span>` : ''}
                    ${phone ? `<span class="phone"> - Tel: ${phone}</span>` : ''}
                </div>
            </div>
        `);
    }

    return option.text;
}

/**
 * Formatear selección de propietarios
 */
function formatOwnerSelection(option) {
    return option.text;
}

/**
 * Formatear opciones de parámetros de signos vitales
 */
function formatVitalParameterOption(option) {
    if (!option.id) {
        return option.text;
    }

    const $option = $(option.element);
    const unit = $option.data('unit');
    const normalRange = $option.data('normal-range');
    const category = $option.data('category');

    if (unit || normalRange || category) {
        return $(`
            <div class="select2-vital-option">
                <div class="parameter-name">${option.text}</div>
                <div class="parameter-details">
                    ${category ? `<span class="category">${category}</span>` : ''}
                    ${unit ? `<span class="unit"> (${unit})</span>` : ''}
                    ${normalRange ? `<span class="range"> - Normal: ${normalRange}</span>` : ''}
                </div>
            </div>
        `);
    }

    return option.text;
}

/**
 * Función para refrescar todos los Select2 en una página
 */
function refreshAllSelect2() {
    $('.select2-enabled, .select2-pet, .select2-veterinarian, .select2-owner, .select2-clinic, .select2-species, .select2-vital-parameter').each(function() {
        if ($(this).hasClass('select2-hidden-accessible')) {
            $(this).select2('destroy');
        }
        initializeSelect($(this));
    });
}

/**
 * Función para agregar Select2 a un formulario específico
 */
function initializeFormSelect2(formSelector) {
    $(formSelector).find('select').each(function() {
        initializeSelect($(this));
    });
}

// Exponer funciones globalmente
window.initializeSelect = initializeSelect;
window.initializeDynamicSelects = initializeDynamicSelects;
window.refreshAllSelect2 = refreshAllSelect2;
window.initializeFormSelect2 = initializeFormSelect2;

