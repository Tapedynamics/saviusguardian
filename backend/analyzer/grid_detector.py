import pandas as pd
import numpy as np
from collections import defaultdict

class GridDetector:
    """Rilevatore di Grid Trading System"""

    def __init__(self, min_pattern_length=3, price_tolerance=0.001):
        """
        Args:
            min_pattern_length: Numero minimo di trade per considerare un pattern
            price_tolerance: Tolleranza percentuale per considerare prezzi simili
        """
        self.min_pattern = min_pattern_length
        self.price_tolerance = price_tolerance
        self.violations = []

    def analyze(self, df):
        """Analizza il DataFrame per rilevare grid trading"""
        if df is None or len(df) == 0:
            return {"grid_detected": False, "violations": [], "score": 0}

        required_cols = ['Simbolo', 'Prezzo esecuzione']
        if not all(col in df.columns for col in required_cols):
            return {"error": f"Colonne mancanti. Richieste: {required_cols}"}

        self.violations = []

        # Filtra solo ordini con prezzo
        df_with_price = df[df['Prezzo esecuzione'].notna()].copy()

        if len(df_with_price) < self.min_pattern:
            return {"grid_detected": False, "violations": [], "score": 0}

        # Analizza per simbolo
        for symbol in df_with_price['Simbolo'].unique():
            symbol_trades = df_with_price[df_with_price['Simbolo'] == symbol].sort_values('Ora eseuzione')

            if len(symbol_trades) < self.min_pattern:
                continue

            # Rileva pattern di grid
            self._detect_equal_distance_pattern(symbol_trades, symbol)
            self._detect_repetitive_levels(symbol_trades, symbol)
            self._detect_equal_lot_sizes(symbol_trades, symbol)

        # Calcola score
        score = self._calculate_risk_score()

        return {
            "grid_detected": len(self.violations) > 0,
            "violations": self.violations,
            "score": score,
            "stats": {
                "total_violations": len(self.violations),
                "equal_distance_patterns": len([v for v in self.violations if v['pattern_type'] == 'equal_distance']),
                "repetitive_levels": len([v for v in self.violations if v['pattern_type'] == 'repetitive_levels']),
                "equal_lots": len([v for v in self.violations if v['pattern_type'] == 'equal_lots'])
            }
        }

    def _detect_equal_distance_pattern(self, symbol_trades, symbol):
        """Rileva pattern con distanze uguali tra prezzi di esecuzione"""
        prices = symbol_trades['Prezzo esecuzione'].values
        trade_ids = symbol_trades['#'].values if '#' in symbol_trades.columns else list(range(len(symbol_trades)))

        if len(prices) < self.min_pattern:
            return

        # Calcola differenze tra prezzi consecutivi
        price_diffs = np.diff(prices)

        # Trova sequenze di differenze simili
        for i in range(len(price_diffs) - self.min_pattern + 2):
            # Prendi una finestra di differenze
            window = price_diffs[i:i + self.min_pattern - 1]

            if len(window) < self.min_pattern - 1:
                continue

            # Calcola la distanza media
            avg_distance = np.abs(np.mean(window))

            if avg_distance == 0:
                continue

            # Verifica se le distanze sono simili (entro tolleranza)
            normalized_diffs = np.abs(window) / avg_distance
            std_dev = np.std(normalized_diffs)

            # Se lo standard deviation è basso, è un pattern regolare
            if std_dev < 0.1:  # Molto regolare
                self.violations.append({
                    "pattern_type": "equal_distance",
                    "symbol": symbol,
                    "trade_ids": trade_ids[i:i + self.min_pattern].tolist(),
                    "prices": prices[i:i + self.min_pattern].tolist(),
                    "avg_distance": float(avg_distance),
                    "pattern_length": len(window) + 1,
                    "severity": "high" if len(window) >= 5 else "medium"
                })

    def _detect_repetitive_levels(self, symbol_trades, symbol):
        """Rileva livelli di prezzo ripetuti (stesso prezzo usato più volte)"""
        prices = symbol_trades['Prezzo esecuzione'].values
        trade_ids = symbol_trades['#'].values if '#' in symbol_trades.columns else list(range(len(symbol_trades)))
        times = symbol_trades['Ora eseuzione'].values if 'Ora eseuzione' in symbol_trades.columns else [None] * len(prices)

        # Raggruppa prezzi simili
        price_groups = defaultdict(list)

        for i, price in enumerate(prices):
            # Trova il gruppo più vicino
            found_group = False
            for group_price in list(price_groups.keys()):
                if abs(price - group_price) / group_price < self.price_tolerance:
                    price_groups[group_price].append({
                        'index': i,
                        'trade_id': trade_ids[i],
                        'price': price,
                        'time': times[i]
                    })
                    found_group = True
                    break

            if not found_group:
                price_groups[price].append({
                    'index': i,
                    'trade_id': trade_ids[i],
                    'price': price,
                    'time': times[i]
                })

        # Trova gruppi con molte ripetizioni
        for group_price, trades in price_groups.items():
            if len(trades) >= self.min_pattern:
                self.violations.append({
                    "pattern_type": "repetitive_levels",
                    "symbol": symbol,
                    "price_level": float(group_price),
                    "occurrences": len(trades),
                    "trade_ids": [t['trade_id'] for t in trades],
                    "times": [str(t['time']) for t in trades if t['time'] is not None],
                    "severity": "high" if len(trades) >= 5 else "medium"
                })

    def _detect_equal_lot_sizes(self, symbol_trades, symbol):
        """Rileva pattern di lotti uguali ripetuti (tipico dei grid system)"""
        if 'Qta eseguita' not in symbol_trades.columns:
            return

        lots = symbol_trades['Qta eseguita'].values
        trade_ids = symbol_trades['#'].values if '#' in symbol_trades.columns else list(range(len(symbol_trades)))

        if len(lots) < self.min_pattern:
            return

        # Conta occorrenze di ogni lot size
        lot_counts = defaultdict(list)

        for i, lot in enumerate(lots):
            if pd.notna(lot):
                lot_counts[lot].append({
                    'index': i,
                    'trade_id': trade_ids[i]
                })

        # Trova lot size ripetute molte volte
        for lot_size, trades in lot_counts.items():
            if len(trades) >= self.min_pattern:
                # Verifica che siano consecutive o quasi
                indices = [t['index'] for t in trades]

                # Calcola quante sono in sequenza
                consecutive_count = 1
                max_consecutive = 1

                for i in range(1, len(indices)):
                    if indices[i] - indices[i-1] <= 2:  # Ammette 1 trade diverso in mezzo
                        consecutive_count += 1
                        max_consecutive = max(max_consecutive, consecutive_count)
                    else:
                        consecutive_count = 1

                if max_consecutive >= self.min_pattern:
                    self.violations.append({
                        "pattern_type": "equal_lots",
                        "symbol": symbol,
                        "lot_size": float(lot_size),
                        "occurrences": len(trades),
                        "max_consecutive": max_consecutive,
                        "trade_ids": [t['trade_id'] for t in trades],
                        "severity": "medium" if max_consecutive >= 5 else "low"
                    })

    def _calculate_risk_score(self):
        """Calcola score di rischio grid trading (0-100)"""
        if not self.violations:
            return 0

        score = 0

        # Pattern a distanza uguale è molto indicativo
        equal_distance = [v for v in self.violations if v['pattern_type'] == 'equal_distance']
        score += min(len(equal_distance) * 25, 50)

        # Livelli ripetitivi
        repetitive = [v for v in self.violations if v['pattern_type'] == 'repetitive_levels']
        score += min(len(repetitive) * 15, 30)

        # Lotti uguali
        equal_lots = [v for v in self.violations if v['pattern_type'] == 'equal_lots']
        score += min(len(equal_lots) * 10, 20)

        return min(int(score), 100)
