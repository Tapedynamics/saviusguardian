import pandas as pd
from datetime import datetime
import re

class TradeDataParser:
    """Parser per i dati delle operazioni di trading incollati dall'utente"""

    EXPECTED_COLUMNS = [
        'Simbolo', 'Ora inserimento', 'Ora eseuzione', 'Cancel time',
        'Tipo ordine', 'Stato', 'Prezzo inserimento', 'Prezzo esecuzione',
        'Quantità totale', 'Qta eseguita', 'Sorgente', 'Piattaforma', 'IP', 'Motivo'
    ]

    def __init__(self):
        self.df = None
        self.errors = []

    def parse(self, raw_data):
        """
        Parsa i dati incollati dall'utente.
        Supporta formati: TSV, CSV, o tabulare con spazi multipli
        """
        try:
            # Prova prima con tab separator (TSV)
            lines = raw_data.strip().split('\n')

            # Rimuovi righe vuote
            lines = [line for line in lines if line.strip()]

            if len(lines) < 2:
                self.errors.append("Dati insufficienti: almeno 2 righe necessarie (header + dati)")
                return None

            # Prova diversi separatori
            separators = ['\t', ',', '|', ';']

            for sep in separators:
                try:
                    # Prova a parsare con questo separatore
                    from io import StringIO
                    df = pd.read_csv(StringIO(raw_data), sep=sep, skipinitialspace=True)

                    # Verifica che abbiamo colonne ragionevoli
                    if len(df.columns) >= 10:
                        self.df = df
                        self._clean_data()
                        return self.df
                except:
                    continue

            # Se nessun separatore ha funzionato, prova con spazi multipli
            try:
                df = pd.read_csv(StringIO(raw_data), sep=r'\s+', engine='python')
                if len(df.columns) >= 10:
                    self.df = df
                    self._clean_data()
                    return self.df
            except:
                pass

            self.errors.append("Impossibile parsare i dati. Verifica il formato.")
            return None

        except Exception as e:
            self.errors.append(f"Errore nel parsing: {str(e)}")
            return None

    def _clean_data(self):
        """Pulisce e normalizza i dati"""
        if self.df is None:
            return

        # Rimuovi spazi bianchi dai nomi delle colonne
        self.df.columns = self.df.columns.str.strip()

        # Converti date in datetime
        date_columns = ['Ora inserimento', 'Ora eseuzione', 'Cancel time']
        for col in date_columns:
            if col in self.df.columns:
                try:
                    self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
                except:
                    pass

        # Converti prezzi e quantità in numerici
        numeric_columns = ['Prezzo inserimento', 'Prezzo esecuzione', 'Quantità totale', 'Qta eseguita']
        for col in numeric_columns:
            if col in self.df.columns:
                try:
                    self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
                except:
                    pass

        # Pulisci IP
        if 'IP' in self.df.columns:
            self.df['IP'] = self.df['IP'].astype(str).str.strip()

        # Aggiungi colonna ID trade se non presente
        if '#' not in self.df.columns:
            self.df.insert(0, '#', range(1, len(self.df) + 1))

    def get_summary(self):
        """Restituisce un sommario dei dati parsati"""
        if self.df is None:
            return {"error": "Nessun dato parsato"}

        return {
            "total_trades": len(self.df),
            "columns": list(self.df.columns),
            "date_range": {
                "start": str(self.df['Ora eseuzione'].min()) if 'Ora eseuzione' in self.df.columns else None,
                "end": str(self.df['Ora eseuzione'].max()) if 'Ora eseuzione' in self.df.columns else None
            },
            "unique_symbols": self.df['Simbolo'].nunique() if 'Simbolo' in self.df.columns else 0,
            "unique_ips": self.df['IP'].nunique() if 'IP' in self.df.columns else 0
        }

    def validate(self):
        """Valida che i dati abbiano le colonne necessarie"""
        if self.df is None:
            return False, ["Nessun dato da validare"]

        missing_columns = []
        required_for_analysis = ['Simbolo', 'Ora eseuzione', 'IP']

        for col in required_for_analysis:
            if col not in self.df.columns:
                missing_columns.append(col)

        if missing_columns:
            return False, [f"Colonne mancanti: {', '.join(missing_columns)}"]

        return True, []
