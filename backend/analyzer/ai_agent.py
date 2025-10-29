import anthropic
import os
import json

class AIAgent:
    """
    AI Agent per analisi avanzata delle violazioni
    Utilizza Claude per fornire insights e raccomandazioni
    """

    def __init__(self, api_key=None):
        """
        Args:
            api_key: Chiave API di Anthropic (se None, usa variabile d'ambiente)
        """
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            print("Warning: ANTHROPIC_API_KEY non impostata. L'AI Agent non funzionerà.")
            self.client = None
        else:
            self.client = anthropic.Anthropic(api_key=self.api_key)

    def analyze_violations(self, detection_results, trade_summary):
        """
        Analizza i risultati dei detector e fornisce un report dettagliato

        Args:
            detection_results: Dict con risultati da tutti i detector
            trade_summary: Sommario dei dati di trading

        Returns:
            Dict con analisi AI
        """
        if not self.client:
            return {
                "error": "AI Agent non configurato (manca ANTHROPIC_API_KEY)",
                "recommendation": "Configurare la chiave API per abilitare l'analisi AI"
            }

        # Prepara il prompt per Claude
        prompt = self._build_analysis_prompt(detection_results, trade_summary)

        try:
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            analysis_text = message.content[0].text

            return {
                "success": True,
                "analysis": analysis_text,
                "model_used": "claude-3-5-sonnet-20241022",
                "usage": {
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens
                }
            }

        except Exception as e:
            return {
                "error": f"Errore nell'analisi AI: {str(e)}",
                "success": False
            }

    def _build_analysis_prompt(self, detection_results, trade_summary):
        """Costruisce il prompt per l'analisi AI"""

        prompt = f"""Sei un esperto analista di trading per una prop firm di futures trading.
Il tuo compito è analizzare le operazioni di un trader durante la fase di valutazione e identificare se ci sono violazioni delle regole.

REGOLE DA VERIFICARE:
1. HFT (High Frequency Trading): Trade troppo ravvicinati nel tempo
2. Hedging: Posizioni opposte su strumenti uguali o correlati
3. Grid Trading: Pattern ripetitivi nei prezzi o nelle quantità
4. Cambio IP: Utilizzo di IP diversi (NON PERMESSO)

DATI DEL TRADER:
{json.dumps(trade_summary, indent=2)}

RISULTATI RILEVAMENTO:

HFT Detection:
{json.dumps(detection_results.get('hft', {}), indent=2)}

Hedging Detection:
{json.dumps(detection_results.get('hedging', {}), indent=2)}

Grid Trading Detection:
{json.dumps(detection_results.get('grid', {}), indent=2)}

IP Violations:
{json.dumps(detection_results.get('ip', {}), indent=2)}

COMPITI:
1. Analizza i risultati e identifica le violazioni più gravi
2. Valuta se il trader ha cercato di aggirare le regole intenzionalmente
3. Fornisci una valutazione complessiva (APPROVATO / RIFIUTATO / RICHIEDE REVISIONE MANUALE)
4. Spiega i motivi della tua decisione in modo chiaro e conciso
5. Se ci sono violazioni, specifica quali e quanto sono gravi
6. Se non ci sono violazioni evidenti, conferma che il trader ha operato correttamente

FORMATO RISPOSTA:
Struttura la tua risposta in questo modo:

## VALUTAZIONE FINALE
[APPROVATO / RIFIUTATO / RICHIEDE REVISIONE MANUALE]

## SCORE DI RISCHIO COMPLESSIVO
[0-100, dove 0 = nessun rischio, 100 = violazioni gravi]

## VIOLAZIONI RILEVATE
[Lista delle violazioni trovate, con gravità]

## ANALISI DETTAGLIATA
[Spiegazione delle tue conclusioni]

## RACCOMANDAZIONI
[Cosa fare con questo trader - approvare per payout, rifiutare, o richiedere ulteriori controlli]
"""

        return prompt

    def get_quick_summary(self, detection_results):
        """Genera un sommario veloce senza chiamare l'API"""
        total_score = 0
        violations = []

        if detection_results.get('hft', {}).get('hft_detected'):
            score = detection_results['hft'].get('score', 0)
            total_score += score
            violations.append(f"HFT (score: {score})")

        if detection_results.get('hedging', {}).get('hedging_detected'):
            score = detection_results['hedging'].get('score', 0)
            total_score += score
            violations.append(f"Hedging (score: {score})")

        if detection_results.get('grid', {}).get('grid_detected'):
            score = detection_results['grid'].get('score', 0)
            total_score += score
            violations.append(f"Grid Trading (score: {score})")

        if detection_results.get('ip', {}).get('ip_violations_detected'):
            score = detection_results['ip'].get('score', 0)
            total_score += score
            violations.append(f"IP Violation (score: {score})")

        avg_score = total_score / 4 if violations else 0

        if avg_score >= 70:
            status = "RIFIUTATO"
        elif avg_score >= 40:
            status = "RICHIEDE REVISIONE"
        else:
            status = "APPROVATO"

        return {
            "status": status,
            "overall_score": int(avg_score),
            "violations_found": violations,
            "violation_count": len(violations)
        }
