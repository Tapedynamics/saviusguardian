from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from dotenv import load_dotenv

from analyzer import (
    TradeDataParser,
    HFTDetector,
    HedgingDetector,
    GridDetector,
    IPDetector
)
from analyzer.ai_agent import AIAgent

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='../frontend')
CORS(app)

# Inizializza AI Agent
ai_agent = AIAgent()

@app.route('/')
def index():
    """Serve la homepage"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    """Serve file statici"""
    return send_from_directory(app.static_folder, path)

@app.route('/api/analyze', methods=['POST'])
def analyze_trades():
    """
    Endpoint principale per analizzare i dati di trading

    Body: {
        "data": "string con dati tabulari",
        "options": {
            "hft_min_seconds": 5,
            "hft_max_per_minute": 10,
            "hedging_time_window": 60,
            "grid_min_pattern": 3,
            "allow_ip_change": false
        }
    }
    """
    try:
        body = request.get_json()

        if not body or 'data' not in body:
            return jsonify({"error": "Campo 'data' mancante"}), 400

        raw_data = body['data']
        options = body.get('options', {})

        # 1. Parse dei dati
        parser = TradeDataParser()
        df = parser.parse(raw_data)

        if df is None:
            return jsonify({
                "error": "Impossibile parsare i dati",
                "details": parser.errors
            }), 400

        # Valida dati
        valid, errors = parser.validate()
        if not valid:
            return jsonify({
                "error": "Dati non validi",
                "details": errors
            }), 400

        summary = parser.get_summary()

        # 2. Esegui tutti i detector
        results = {}

        # HFT Detection
        hft_detector = HFTDetector(
            min_seconds_between_trades=options.get('hft_min_seconds', 5),
            max_trades_per_minute=options.get('hft_max_per_minute', 10)
        )
        results['hft'] = hft_detector.analyze(df)

        # Hedging Detection
        hedging_detector = HedgingDetector(
            time_window_minutes=options.get('hedging_time_window', 60)
        )
        results['hedging'] = hedging_detector.analyze(df)

        # Grid Detection
        grid_detector = GridDetector(
            min_pattern_length=options.get('grid_min_pattern', 3)
        )
        results['grid'] = grid_detector.analyze(df)

        # IP Detection
        ip_detector = IPDetector(
            allow_ip_change=options.get('allow_ip_change', False)
        )
        results['ip'] = ip_detector.analyze(df)

        # 3. AI Analysis (se disponibile)
        quick_summary = ai_agent.get_quick_summary(results)

        ai_analysis = None
        if options.get('enable_ai_analysis', False):
            ai_analysis = ai_agent.analyze_violations(results, summary)

        # 4. Prepara risposta
        response = {
            "success": True,
            "summary": summary,
            "detection_results": results,
            "quick_summary": quick_summary,
            "ai_analysis": ai_analysis
        }

        return jsonify(response), 200

    except Exception as e:
        return jsonify({
            "error": "Errore nell'analisi",
            "details": str(e)
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "version": "1.0.0",
        "ai_enabled": ai_agent.client is not None
    }), 200

@app.route('/api/config', methods=['GET'])
def get_config():
    """Restituisce la configurazione disponibile"""
    return jsonify({
        "default_options": {
            "hft_min_seconds": 5,
            "hft_max_per_minute": 10,
            "hedging_time_window": 60,
            "grid_min_pattern": 3,
            "allow_ip_change": False,
            "enable_ai_analysis": False
        },
        "ai_available": ai_agent.client is not None
    }), 200

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'True').lower() == 'true'

    print(f"""
    =========================================
        SAVIUS GUARDIAN - Backend
      Sistema di Rilevamento Violazioni
    =========================================

    Server running on: http://localhost:{port}
    Debug mode: {debug}
    AI Agent: {'Enabled' if ai_agent.client else 'Disabled (set ANTHROPIC_API_KEY)'}
    """)

    app.run(host='0.0.0.0', port=port, debug=debug)
