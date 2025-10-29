// Savius Guardian - Frontend Application

const API_BASE_URL = 'http://localhost:5000/api';

// Elements
const elements = {
    statusDot: document.getElementById('statusDot'),
    statusText: document.getElementById('statusText'),
    tradeData: document.getElementById('tradeData'),
    analyzeBtn: document.getElementById('analyzeBtn'),
    analyzeText: document.getElementById('analyzeText'),
    loadingSpinner: document.getElementById('loadingSpinner'),
    newAnalysisBtn: document.getElementById('newAnalysisBtn'),
    retryBtn: document.getElementById('retryBtn'),
    inputSection: document.getElementById('inputSection'),
    resultsSection: document.getElementById('resultsSection'),
    errorSection: document.getElementById('errorSection'),
    errorMessage: document.getElementById('errorMessage'),

    // Results elements
    overallStatus: document.getElementById('overallStatus'),
    riskScore: document.getElementById('riskScore'),
    totalTrades: document.getElementById('totalTrades'),
    violationCount: document.getElementById('violationCount'),
    uniqueSymbols: document.getElementById('uniqueSymbols'),
    uniqueIPs: document.getElementById('uniqueIPs'),

    // Detection cards
    hftBadge: document.getElementById('hftBadge'),
    hftScore: document.getElementById('hftScore'),
    hftDetails: document.getElementById('hftDetails'),
    hedgingBadge: document.getElementById('hedgingBadge'),
    hedgingScore: document.getElementById('hedgingScore'),
    hedgingDetails: document.getElementById('hedgingDetails'),
    gridBadge: document.getElementById('gridBadge'),
    gridScore: document.getElementById('gridScore'),
    gridDetails: document.getElementById('gridDetails'),
    ipBadge: document.getElementById('ipBadge'),
    ipScore: document.getElementById('ipScore'),
    ipDetails: document.getElementById('ipDetails'),

    // AI and violations
    aiAnalysis: document.getElementById('aiAnalysis'),
    aiContent: document.getElementById('aiContent'),
    violationsList: document.getElementById('violationsList')
};

// Options
function getOptions() {
    return {
        hft_min_seconds: parseInt(document.getElementById('hftMinSeconds').value),
        hft_max_per_minute: parseInt(document.getElementById('hftMaxPerMinute').value),
        hedging_time_window: parseInt(document.getElementById('hedgingWindow').value),
        grid_min_pattern: parseInt(document.getElementById('gridPattern').value),
        allow_ip_change: false,
        enable_ai_analysis: document.getElementById('enableAI').checked
    };
}

// Check backend health
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();

        if (data.status === 'healthy') {
            elements.statusDot.classList.remove('offline');
            elements.statusText.textContent = 'Sistema Operativo';
        } else {
            throw new Error('Backend non disponibile');
        }
    } catch (error) {
        elements.statusDot.classList.add('offline');
        elements.statusText.textContent = 'Backend Offline';
        console.error('Health check failed:', error);
    }
}

// Analyze trades
async function analyzeTrades() {
    const tradeData = elements.tradeData.value.trim();

    if (!tradeData) {
        showError('Inserisci i dati di trading da analizzare');
        return;
    }

    // Show loading state
    elements.analyzeBtn.disabled = true;
    elements.analyzeText.style.display = 'none';
    elements.loadingSpinner.style.display = 'inline-block';

    try {
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                data: tradeData,
                options: getOptions()
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Errore nell\'analisi');
        }

        const result = await response.json();
        displayResults(result);

    } catch (error) {
        showError(error.message);
    } finally {
        elements.analyzeBtn.disabled = false;
        elements.analyzeText.style.display = 'inline';
        elements.loadingSpinner.style.display = 'none';
    }
}

// Display results
function displayResults(data) {
    elements.inputSection.style.display = 'none';
    elements.errorSection.style.display = 'none';
    elements.resultsSection.style.display = 'block';

    // Summary
    const { summary, detection_results, quick_summary, ai_analysis } = data;

    elements.totalTrades.textContent = summary.total_trades;
    elements.uniqueSymbols.textContent = summary.unique_symbols;
    elements.uniqueIPs.textContent = summary.unique_ips;
    elements.violationCount.textContent = quick_summary.violation_count;

    // Overall status
    elements.overallStatus.textContent = quick_summary.status;
    elements.overallStatus.className = 'status-badge';

    if (quick_summary.status === 'APPROVATO') {
        elements.overallStatus.classList.add('approved');
    } else if (quick_summary.status === 'RIFIUTATO') {
        elements.overallStatus.classList.add('rejected');
    } else {
        elements.overallStatus.classList.add('review');
    }

    elements.riskScore.textContent = quick_summary.overall_score;

    // HFT Detection
    displayDetection(
        'hft',
        detection_results.hft,
        elements.hftBadge,
        elements.hftScore,
        elements.hftDetails
    );

    // Hedging Detection
    displayDetection(
        'hedging',
        detection_results.hedging,
        elements.hedgingBadge,
        elements.hedgingScore,
        elements.hedgingDetails
    );

    // Grid Detection
    displayDetection(
        'grid',
        detection_results.grid,
        elements.gridBadge,
        elements.gridScore,
        elements.gridDetails
    );

    // IP Detection
    displayDetection(
        'ip',
        detection_results.ip,
        elements.ipBadge,
        elements.ipScore,
        elements.ipDetails
    );

    // Display all violations
    displayAllViolations(detection_results);

    // AI Analysis
    if (ai_analysis && ai_analysis.success) {
        elements.aiAnalysis.style.display = 'block';
        elements.aiContent.textContent = ai_analysis.analysis;
    } else {
        elements.aiAnalysis.style.display = 'none';
    }
}

// Display individual detection
function displayDetection(type, result, badgeEl, scoreEl, detailsEl) {
    const detected = result[`${type}_detected`] || result.ip_violations_detected || result.hft_detected || result.hedging_detected || result.grid_detected;

    badgeEl.textContent = detected ? 'RILEVATO' : 'OK';
    badgeEl.className = 'detection-badge ' + (detected ? 'fail' : 'pass');

    scoreEl.textContent = `Score: ${result.score || 0}`;

    // Build details
    let detailsHTML = '';

    if (result.stats) {
        detailsHTML += '<ul>';
        for (const [key, value] of Object.entries(result.stats)) {
            const label = formatStatLabel(key);
            const formattedValue = formatStatValue(value);
            detailsHTML += `<li><strong>${label}:</strong> ${formattedValue}</li>`;
        }
        detailsHTML += '</ul>';
    }

    if (detected && result.violations) {
        detailsHTML += `<p style="margin-top: 10px;"><strong>Violazioni trovate:</strong> ${result.violations.length}</p>`;
    }

    detailsEl.innerHTML = detailsHTML || '<p>Nessuna anomalia rilevata</p>';
}

// Display all violations
function displayAllViolations(detectionResults) {
    let allViolations = [];

    // Collect all violations
    if (detectionResults.hft.violations) {
        allViolations = allViolations.concat(
            detectionResults.hft.violations.map(v => ({ ...v, category: 'HFT' }))
        );
    }

    if (detectionResults.hedging.violations) {
        allViolations = allViolations.concat(
            detectionResults.hedging.violations.map(v => ({ ...v, category: 'Hedging' }))
        );
    }

    if (detectionResults.grid.violations) {
        allViolations = allViolations.concat(
            detectionResults.grid.violations.map(v => ({ ...v, category: 'Grid Trading' }))
        );
    }

    if (detectionResults.ip.violations) {
        allViolations = allViolations.concat(
            detectionResults.ip.violations.map(v => ({ ...v, category: 'IP Violation' }))
        );
    }

    if (allViolations.length === 0) {
        elements.violationsList.innerHTML = '<p style="color: var(--success-color); text-align: center; padding: 20px;">✅ Nessuna violazione rilevata</p>';
        return;
    }

    // Sort by severity
    const severityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
    allViolations.sort((a, b) => {
        const sevA = severityOrder[a.severity] || 999;
        const sevB = severityOrder[b.severity] || 999;
        return sevA - sevB;
    });

    // Display violations
    let html = '';
    allViolations.forEach((violation, index) => {
        html += `
            <div class="violation-item ${violation.severity || 'medium'}">
                <div class="violation-header">
                    <span class="violation-type">${violation.category} - ${formatViolationType(violation.type || violation.hedging_type || violation.pattern_type)}</span>
                    <span class="violation-severity ${violation.severity || 'medium'}">${(violation.severity || 'medium').toUpperCase()}</span>
                </div>
                <div class="violation-body">
                    ${formatViolationDetails(violation)}
                </div>
            </div>
        `;
    });

    elements.violationsList.innerHTML = html;
}

// Format violation type
function formatViolationType(type) {
    const types = {
        'rapid_execution': 'Esecuzione Rapida',
        'high_frequency_burst': 'Burst Alta Frequenza',
        'same_instrument': 'Stesso Strumento',
        'correlated_instruments': 'Strumenti Correlati',
        'equal_distance': 'Distanza Uguale',
        'repetitive_levels': 'Livelli Ripetitivi',
        'equal_lots': 'Lotti Uguali',
        'ip_change': 'Cambio IP',
        'simultaneous_ips': 'IP Simultanei'
    };
    return types[type] || type;
}

// Format violation details
function formatViolationDetails(violation) {
    let details = [];

    for (const [key, value] of Object.entries(violation)) {
        if (['category', 'type', 'severity', 'hedging_type', 'pattern_type'].includes(key)) continue;

        const label = formatStatLabel(key);
        const formattedValue = formatStatValue(value);

        details.push(`<strong>${label}:</strong> ${formattedValue}`);
    }

    return details.join('<br>');
}

// Format stat label
function formatStatLabel(key) {
    const labels = {
        'total_trades': 'Totale Trade',
        'rapid_trades_count': 'Trade Rapidi',
        'high_frequency_minutes': 'Minuti Alta Frequenza',
        'avg_time_between_trades': 'Tempo Medio',
        'min_time_between_trades': 'Tempo Minimo',
        'total_violations': 'Violazioni Totali',
        'same_instrument': 'Stesso Strumento',
        'correlated_instruments': 'Strumenti Correlati',
        'unique_ips': 'IP Unici',
        'ip_list': 'Lista IP',
        'trades_per_ip': 'Trade per IP',
        'trade_count': 'Conteggio',
        'occurrences': 'Occorrenze',
        'symbol': 'Simbolo',
        'symbol1': 'Simbolo 1',
        'symbol2': 'Simbolo 2',
        'from_ip': 'Da IP',
        'to_ip': 'A IP',
        'time': 'Orario',
        'seconds_from_previous': 'Secondi dal precedente',
        'time_difference_seconds': 'Differenza tempo (s)',
        'minute': 'Minuto',
        'ips': 'IP',
        'correlation_type': 'Tipo Correlazione',
        'correlation_strength': 'Forza Correlazione'
    };
    return labels[key] || key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

// Format stat value
function formatStatValue(value) {
    if (Array.isArray(value)) {
        if (value.length > 5) {
            return `${value.slice(0, 5).join(', ')}... (+${value.length - 5})`;
        }
        return value.join(', ');
    }

    if (typeof value === 'object' && value !== null) {
        return JSON.stringify(value, null, 2);
    }

    return value;
}

// Show error
function showError(message) {
    elements.inputSection.style.display = 'none';
    elements.resultsSection.style.display = 'none';
    elements.errorSection.style.display = 'block';
    elements.errorMessage.textContent = message;
}

// Reset to input
function resetToInput() {
    elements.inputSection.style.display = 'block';
    elements.resultsSection.style.display = 'none';
    elements.errorSection.style.display = 'none';
}

// Event listeners
elements.analyzeBtn.addEventListener('click', analyzeTrades);
elements.newAnalysisBtn.addEventListener('click', resetToInput);
elements.retryBtn.addEventListener('click', resetToInput);

// Initialize
checkHealth();
setInterval(checkHealth, 30000); // Check every 30 seconds
