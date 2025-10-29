import pandas as pd
from datetime import timedelta
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from utils.correlations import are_correlated, normalize_symbol

class HedgingDetector:
    """Rilevatore di Hedging (posizioni opposte su strumenti correlati)"""

    def __init__(self, time_window_minutes=60):
        """
        Args:
            time_window_minutes: Finestra temporale per considerare posizioni sovrapposte
        """
        self.time_window = timedelta(minutes=time_window_minutes)
        self.violations = []

    def analyze(self, df):
        """Analizza il DataFrame per rilevare hedging"""
        if df is None or len(df) == 0:
            return {"hedging_detected": False, "violations": [], "score": 0}

        required_cols = ['Simbolo', 'Ora eseuzione', 'Tipo ordine']
        if not all(col in df.columns for col in required_cols):
            return {"error": f"Colonne mancanti. Richieste: {required_cols}"}

        self.violations = []

        # Filtra solo ordini eseguiti
        df_executed = df[df['Stato'].str.lower().isin(['eseguito', 'filled', 'executed'])] if 'Stato' in df.columns else df.copy()
        df_executed = df_executed.sort_values('Ora eseuzione').copy()

        # Analizza posizioni aperte nel tempo
        self._detect_same_instrument_hedging(df_executed)
        self._detect_correlated_hedging(df_executed)

        # Calcola score
        score = self._calculate_risk_score()

        return {
            "hedging_detected": len(self.violations) > 0,
            "violations": self.violations,
            "score": score,
            "stats": {
                "total_violations": len(self.violations),
                "same_instrument": len([v for v in self.violations if v['hedging_type'] == 'same_instrument']),
                "correlated_instruments": len([v for v in self.violations if v['hedging_type'] == 'correlated_instruments'])
            }
        }

    def _is_closing_trade(self, trade):
        """Verifica se un trade è una chiusura di posizione"""
        if 'Motivo' in trade and pd.notna(trade['Motivo']):
            motivo = str(trade['Motivo']).lower()
            # Bracket order, liquidation, o chiusura = non è apertura nuova posizione
            return any(word in motivo for word in ['bracket', 'liquidation', 'close', 'flat', 'exit'])

        if 'Sorgente' in trade and pd.notna(trade['Sorgente']):
            sorgente = str(trade['Sorgente']).lower()
            return 'bracket' in sorgente

        return False

    def _detect_same_instrument_hedging(self, df):
        """Rileva posizioni opposte sullo stesso strumento (vero hedging, non chiusure)"""
        # Raggruppa per simbolo
        for symbol in df['Simbolo'].unique():
            symbol_trades = df[df['Simbolo'] == symbol].copy()

            if len(symbol_trades) < 2:
                continue

            # Traccia posizione netta nel tempo
            net_position = 0
            position_history = []

            for idx, trade in symbol_trades.iterrows():
                # Ottieni quantità
                qty = trade.get('Qta eseguita', 0)
                if pd.isna(qty):
                    qty = trade.get('Quantità totale', 0)

                if pd.isna(qty):
                    continue

                qty = float(qty)

                # Aggiorna posizione netta
                old_position = net_position
                net_position += qty

                # Registra stato
                position_history.append({
                    'index': idx,
                    'time': trade['Ora eseuzione'],
                    'qty': qty,
                    'old_position': old_position,
                    'new_position': net_position,
                    'trade': trade,
                    'is_closing': self._is_closing_trade(trade)
                })

                # Hedging rilevato se:
                # 1. Avevo una posizione diversa da zero
                # 2. Il nuovo trade VA NELLA DIREZIONE OPPOSTA ma NON è una chiusura
                # 3. La posizione cambia segno O diventa più grande in valore assoluto dell'altra direzione

                if not self._is_closing_trade(trade):
                    # Se old_position era long (+) e qty è negativa (sell), OK se chiude
                    # Se old_position era short (-) e qty è positiva (buy), OK se chiude
                    # Ma se NON chiude completamente E continua nella direzione opposta = HEDGING

                    if old_position > 0 and qty < 0:
                        # Stavo long, vendo
                        if abs(qty) > abs(old_position):
                            # Vendo più di quello che avevo = inversione posizione senza chiudere = sospetto
                            pass
                    elif old_position < 0 and qty > 0:
                        # Stavo short, compro
                        if abs(qty) > abs(old_position):
                            # Compro più di quello che avevo short = inversione = sospetto
                            pass
                    elif old_position != 0 and ((old_position > 0 and qty < 0) or (old_position < 0 and qty > 0)):
                        # C'è una posizione e faccio operazione opposta che non è marcata come chiusura
                        # Questo potrebbe essere hedging se la posizione non va a zero
                        if net_position != 0 and abs(net_position) < abs(old_position):
                            # Riduco la posizione ma non la chiudo completamente = probabilmente chiusura parziale
                            continue

            # Rileva hedging vero: posizione che cambia segno più volte senza essere marcata come chiusura
            sign_changes = 0
            for i in range(1, len(position_history)):
                prev_pos = position_history[i-1]['new_position']
                curr_pos = position_history[i]['new_position']

                # Se la posizione cambia segno E il trade corrente NON è una chiusura
                if (prev_pos > 0 and curr_pos < 0) or (prev_pos < 0 and curr_pos > 0):
                    if not position_history[i]['is_closing']:
                        sign_changes += 1

                        # Solo se ci sono cambi di segno molto frequenti, considera hedging
                        if sign_changes >= 2:
                            trade1 = position_history[i-1]['trade']
                            trade2 = position_history[i]['trade']

                            self.violations.append({
                                "hedging_type": "same_instrument",
                                "symbol": symbol,
                                "trade1_id": trade1.get('#', position_history[i-1]['index']),
                                "trade1_qty": position_history[i-1]['qty'],
                                "trade1_time": str(trade1['Ora eseuzione']),
                                "trade2_id": trade2.get('#', position_history[i]['index']),
                                "trade2_qty": position_history[i]['qty'],
                                "trade2_time": str(trade2['Ora eseuzione']),
                                "severity": "high",
                                "note": "Cambio direzione frequente senza chiusure marcate"
                            })

    def _detect_correlated_hedging(self, df):
        """Rileva hedging su strumenti correlati"""
        symbols = df['Simbolo'].unique()

        # Controlla ogni coppia di simboli
        for i, symbol1 in enumerate(symbols):
            for symbol2 in symbols[i+1:]:
                correlation = are_correlated(symbol1, symbol2)

                if not correlation['correlated']:
                    continue

                # Trova trade sui due simboli
                trades1 = df[df['Simbolo'] == symbol1].copy()
                trades2 = df[df['Simbolo'] == symbol2].copy()

                # Cerca posizioni opposte temporalmente sovrapposte
                for idx1, trade1 in trades1.iterrows():
                    trade1_type = self._normalize_order_type(trade1['Tipo ordine'])

                    if trade1_type not in ['buy', 'sell']:
                        continue

                    # Cerca trade sul secondo strumento nella finestra temporale
                    overlapping = trades2[
                        (trades2['Ora eseuzione'] <= trade1['Ora eseuzione'] + self.time_window) &
                        (trades2['Ora eseuzione'] >= trade1['Ora eseuzione'] - self.time_window)
                    ]

                    for idx2, trade2 in overlapping.iterrows():
                        trade2_type = self._normalize_order_type(trade2['Tipo ordine'])

                        if trade2_type not in ['buy', 'sell']:
                            continue

                        # Determina se è hedging in base alla correlazione
                        is_hedging = False

                        if correlation['type'] == 'positive' and trade1_type != trade2_type:
                            # Correlazione positiva con posizioni opposte = hedging
                            is_hedging = True
                        elif correlation['type'] == 'negative' and trade1_type == trade2_type:
                            # Correlazione negativa con posizioni uguali = hedging
                            is_hedging = True

                        if is_hedging:
                            time_diff = abs((trade2['Ora eseuzione'] - trade1['Ora eseuzione']).total_seconds())

                            self.violations.append({
                                "hedging_type": "correlated_instruments",
                                "symbol1": symbol1,
                                "symbol2": symbol2,
                                "correlation_type": correlation['type'],
                                "correlation_strength": correlation['strength'],
                                "trade1_id": trade1.get('#', idx1),
                                "trade1_type": trade1_type,
                                "trade1_time": str(trade1['Ora eseuzione']),
                                "trade2_id": trade2.get('#', idx2),
                                "trade2_type": trade2_type,
                                "trade2_time": str(trade2['Ora eseuzione']),
                                "time_difference_seconds": time_diff,
                                "severity": "high" if correlation['strength'] == 'strong' else "medium"
                            })

    def _normalize_order_type(self, order_type):
        """Normalizza il tipo di ordine in buy/sell"""
        if pd.isna(order_type):
            return 'unknown'

        order_type = str(order_type).lower()

        if any(word in order_type for word in ['buy', 'long', 'acquisto', 'compra']):
            return 'buy'
        elif any(word in order_type for word in ['sell', 'short', 'vendita', 'vendi']):
            return 'sell'

        return 'unknown'

    def _calculate_risk_score(self):
        """Calcola score di rischio hedging (0-100)"""
        if not self.violations:
            return 0

        score = 0

        # Same instrument hedging è molto grave
        same_instrument_count = len([v for v in self.violations if v['hedging_type'] == 'same_instrument'])
        score += min(same_instrument_count * 30, 60)

        # Correlated hedging è grave
        correlated_count = len([v for v in self.violations if v['hedging_type'] == 'correlated_instruments'])
        score += min(correlated_count * 20, 40)

        return min(int(score), 100)
