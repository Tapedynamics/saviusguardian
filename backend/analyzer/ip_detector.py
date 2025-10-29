import pandas as pd
from collections import defaultdict

class IPDetector:
    """Rilevatore di cambi IP non autorizzati"""

    def __init__(self, allow_ip_change=False):
        """
        Args:
            allow_ip_change: Se True, permette cambi IP (default: False)
        """
        self.allow_ip_change = allow_ip_change
        self.violations = []

    def analyze(self, df):
        """Analizza il DataFrame per rilevare cambi IP"""
        if df is None or len(df) == 0:
            return {"ip_violations_detected": False, "violations": [], "score": 0}

        if 'IP' not in df.columns:
            return {"error": "Colonna 'IP' mancante"}

        self.violations = []

        # Filtra IP validi
        df_with_ip = df[df['IP'].notna() & (df['IP'] != '') & (df['IP'] != 'nan')].copy()

        if len(df_with_ip) == 0:
            return {"ip_violations_detected": False, "violations": [], "score": 0, "error": "Nessun IP trovato nei dati"}

        # Ottieni tutti gli IP unici usati
        unique_ips = df_with_ip['IP'].unique()

        if len(unique_ips) > 1:
            # Cambio IP rilevato!
            self._detect_ip_changes(df_with_ip, unique_ips)
            self._detect_simultaneous_ips(df_with_ip, unique_ips)

        # Calcola score
        score = self._calculate_risk_score(unique_ips)

        return {
            "ip_violations_detected": len(self.violations) > 0 or (not self.allow_ip_change and len(unique_ips) > 1),
            "violations": self.violations,
            "score": score,
            "stats": {
                "unique_ips": len(unique_ips),
                "ip_list": unique_ips.tolist(),
                "total_trades": len(df_with_ip),
                "trades_per_ip": self._get_trades_per_ip(df_with_ip, unique_ips)
            }
        }

    def _detect_ip_changes(self, df, unique_ips):
        """Rileva cambi di IP nel tempo"""
        if 'Ora eseuzione' in df.columns:
            df_sorted = df.sort_values('Ora eseuzione').copy()
        else:
            df_sorted = df.copy()

        ip_changes = []
        previous_ip = None
        previous_time = None

        for idx, row in df_sorted.iterrows():
            current_ip = row['IP']
            current_time = row.get('Ora eseuzione', None)

            if previous_ip is not None and current_ip != previous_ip:
                time_diff = None
                if previous_time is not None and current_time is not None:
                    time_diff = (current_time - previous_time).total_seconds()

                ip_changes.append({
                    "from_ip": previous_ip,
                    "to_ip": current_ip,
                    "time": str(current_time) if current_time else "N/A",
                    "trade_id": row.get('#', idx),
                    "time_since_last_trade": time_diff
                })

            previous_ip = current_ip
            previous_time = current_time

        for change in ip_changes:
            self.violations.append({
                "type": "ip_change",
                "from_ip": change["from_ip"],
                "to_ip": change["to_ip"],
                "time": change["time"],
                "trade_id": change["trade_id"],
                "time_since_last_trade_seconds": change["time_since_last_trade"],
                "severity": "critical"
            })

    def _detect_simultaneous_ips(self, df, unique_ips):
        """Rileva utilizzo simultaneo di IP diversi (trade nello stesso minuto)"""
        if 'Ora eseuzione' not in df.columns:
            return

        df['minute'] = pd.to_datetime(df['Ora eseuzione']).dt.floor('T')

        # Raggruppa per minuto e conta IP unici
        ips_per_minute = df.groupby('minute')['IP'].apply(lambda x: x.unique())

        for minute, ips in ips_per_minute.items():
            if len(ips) > 1:
                trades_in_minute = df[df['minute'] == minute]

                self.violations.append({
                    "type": "simultaneous_ips",
                    "minute": str(minute),
                    "ips": ips.tolist(),
                    "trade_count": len(trades_in_minute),
                    "trade_ids": trades_in_minute['#'].tolist() if '#' in trades_in_minute.columns else [],
                    "severity": "critical"
                })

    def _get_trades_per_ip(self, df, unique_ips):
        """Conta i trade per ogni IP"""
        trades_per_ip = {}
        for ip in unique_ips:
            count = len(df[df['IP'] == ip])
            trades_per_ip[ip] = count
        return trades_per_ip

    def _calculate_risk_score(self, unique_ips):
        """Calcola score di rischio per violazioni IP (0-100)"""
        if self.allow_ip_change:
            # Se i cambi IP sono permessi, score basso
            return 0

        if len(unique_ips) == 1:
            return 0

        score = 0

        # Ogni IP aggiuntivo aumenta il rischio
        score += min((len(unique_ips) - 1) * 30, 70)

        # Cambi IP multipli
        if len(self.violations) > 0:
            score += min(len(self.violations) * 10, 30)

        return min(int(score), 100)
