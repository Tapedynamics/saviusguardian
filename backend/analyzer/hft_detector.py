import pandas as pd
from datetime import timedelta

class HFTDetector:
    """Rilevatore di High Frequency Trading"""

    def __init__(self, min_seconds_between_trades=5, max_trades_per_minute=10):
        """
        Args:
            min_seconds_between_trades: Tempo minimo in secondi tra due operazioni
            max_trades_per_minute: Numero massimo di trade al minuto
        """
        self.min_seconds = min_seconds_between_trades
        self.max_trades_per_minute = max_trades_per_minute
        self.violations = []

    def analyze(self, df):
        """Analizza il DataFrame per rilevare pattern HFT"""
        if df is None or len(df) == 0:
            return {"hft_detected": False, "violations": [], "score": 0}

        self.violations = []

        # Ordina per timestamp
        if 'Ora eseuzione' not in df.columns:
            return {"error": "Colonna 'Ora eseuzione' mancante"}

        df_sorted = df.sort_values('Ora eseuzione').copy()
        df_sorted = df_sorted[df_sorted['Ora eseuzione'].notna()]

        if len(df_sorted) < 2:
            return {"hft_detected": False, "violations": [], "score": 0}

        # Calcola differenze temporali tra trade consecutivi
        df_sorted['time_diff'] = df_sorted['Ora eseuzione'].diff()

        # Rileva trade troppo ravvicinati
        rapid_trades = df_sorted[df_sorted['time_diff'] < timedelta(seconds=self.min_seconds)]

        for idx, row in rapid_trades.iterrows():
            self.violations.append({
                "type": "rapid_execution",
                "trade_id": row.get('#', idx),
                "symbol": row.get('Simbolo', 'N/A'),
                "time": str(row['Ora eseuzione']),
                "seconds_from_previous": row['time_diff'].total_seconds() if pd.notna(row['time_diff']) else 0,
                "severity": "high" if row['time_diff'].total_seconds() < 1 else "medium"
            })

        # Analizza densità di trading per minuto
        df_sorted['minute'] = df_sorted['Ora eseuzione'].dt.floor('T')
        trades_per_minute = df_sorted.groupby('minute').size()

        high_frequency_minutes = trades_per_minute[trades_per_minute > self.max_trades_per_minute]

        for minute, count in high_frequency_minutes.items():
            trades_in_minute = df_sorted[df_sorted['minute'] == minute]
            self.violations.append({
                "type": "high_frequency_burst",
                "minute": str(minute),
                "trade_count": int(count),
                "trades": trades_in_minute['#'].tolist() if '#' in trades_in_minute.columns else [],
                "severity": "high" if count > self.max_trades_per_minute * 2 else "medium"
            })

        # Calcola score di rischio (0-100)
        score = self._calculate_risk_score(df_sorted, rapid_trades, high_frequency_minutes)

        return {
            "hft_detected": len(self.violations) > 0,
            "violations": self.violations,
            "score": score,
            "stats": {
                "total_trades": len(df_sorted),
                "rapid_trades_count": len(rapid_trades),
                "high_frequency_minutes": len(high_frequency_minutes),
                "avg_time_between_trades": str(df_sorted['time_diff'].mean()),
                "min_time_between_trades": str(df_sorted['time_diff'].min())
            }
        }

    def _calculate_risk_score(self, df_sorted, rapid_trades, high_frequency_minutes):
        """Calcola score di rischio HFT (0-100)"""
        score = 0

        # Percentuale di trade rapidi
        if len(df_sorted) > 0:
            rapid_percentage = (len(rapid_trades) / len(df_sorted)) * 100
            score += min(rapid_percentage * 0.5, 40)

        # Numero di minuti ad alta frequenza
        score += min(len(high_frequency_minutes) * 5, 30)

        # Presenza di trade < 1 secondo
        ultra_rapid = rapid_trades[rapid_trades['time_diff'] < timedelta(seconds=1)]
        if len(ultra_rapid) > 0:
            score += 30

        return min(int(score), 100)
