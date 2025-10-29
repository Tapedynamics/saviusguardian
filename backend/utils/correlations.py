"""
Mapping delle correlazioni tra strumenti finanziari
Utile per rilevare hedging cross-strumento
"""

# Coppie forex principali e correlazioni
FOREX_CORRELATIONS = {
    # Correlazioni positive forti
    "positive_strong": [
        ("EURUSD", "GBPUSD"),
        ("EURUSD", "AUDUSD"),
        ("EURUSD", "NZDUSD"),
        ("GBPUSD", "AUDUSD"),
        ("AUDUSD", "NZDUSD"),
        ("USDCAD", "USDCHF"),
    ],
    # Correlazioni negative forti (inverse)
    "negative_strong": [
        ("EURUSD", "USDCHF"),
        ("GBPUSD", "USDCHF"),
        ("AUDUSD", "USDCHF"),
        ("AUDUSD", "USDCAD"),
        ("NZDUSD", "USDCHF"),
        ("EURUSD", "USDJPY"),
    ],
    # Correlazioni medie
    "positive_medium": [
        ("EURJPY", "GBPJPY"),
        ("EURAUD", "GBPAUD"),
    ],
}

# Indici correlati
INDEX_CORRELATIONS = {
    "positive_strong": [
        ("US30", "US100"),
        ("US30", "SPX500"),
        ("US100", "SPX500"),
        ("GER40", "EU50"),
    ],
}

# Commodities correlate
COMMODITY_CORRELATIONS = {
    "positive_strong": [
        ("XAUUSD", "XAGUSD"),  # Oro e Argento
    ],
    "negative_strong": [
        ("XAUUSD", "USDCHF"),  # Oro e Dollaro
    ],
}

# Crypto correlate
CRYPTO_CORRELATIONS = {
    "positive_strong": [
        ("BTCUSD", "ETHUSD"),
        ("BTCUSD", "XRPUSD"),
    ],
}

# Futures correlati (stessi sottostanti, size diversi)
FUTURES_CORRELATIONS = {
    "positive_strong": [
        # Nasdaq 100 - Full size vs Micro
        ("NQ", "MNQ"),
        ("NQH", "MNQH"),  # March
        ("NQM", "MNQM"),  # June
        ("NQU", "MNQU"),  # September
        ("NQZ", "MNQZ"),  # December

        # S&P 500 - Full size vs Micro vs E-mini
        ("ES", "MES"),
        ("ESH", "MESH"),
        ("ESM", "MESM"),
        ("ESU", "MESU"),
        ("ESZ", "MESZ"),

        # Dow Jones - Full size vs Micro
        ("YM", "MYM"),
        ("YMH", "MYMH"),
        ("YMM", "MYMM"),
        ("YMU", "MYMU"),
        ("YMZ", "MYMZ"),

        # Russell 2000 - Full size vs Micro
        ("RTY", "M2K"),
        ("RTYH", "M2KH"),
        ("RTYM", "M2KM"),
        ("RTYU", "M2KU"),
        ("RTYZ", "M2KZ"),

        # Indici correlati fra loro
        ("NQ", "ES"),  # Nasdaq e S&P500
        ("MNQ", "MES"),  # Micro versions
        ("ES", "YM"),  # S&P500 e Dow
        ("MES", "MYM"),
        ("ES", "RTY"),  # S&P500 e Russell
        ("MES", "M2K"),

        # Crude Oil
        ("CL", "MCL"),  # WTI Full vs Micro
        ("CLH", "MCLH"),
        ("CLM", "MCLM"),
        ("CLU", "MCLU"),
        ("CLZ", "MCLZ"),

        # Gold
        ("GC", "MGC"),  # Gold Full vs Micro
        ("GCG", "MGCG"),
        ("GCJ", "MGCJ"),
        ("GCM", "MGCM"),
        ("GCQ", "MGCQ"),
        ("GCZ", "MGCZ"),
    ],
}


def normalize_symbol(symbol):
    """Normalizza il simbolo rimuovendo suffissi e prefissi comuni"""
    symbol = symbol.upper().strip()
    # Rimuovi suffissi comuni (.fx, .m, ecc)
    symbol = symbol.split('.')[0]
    # Rimuovi spazi
    symbol = symbol.replace(' ', '')
    return symbol


def are_correlated(symbol1, symbol2, correlation_type="any"):
    """
    Verifica se due simboli sono correlati

    Args:
        symbol1: Primo simbolo
        symbol2: Secondo simbolo
        correlation_type: "positive", "negative", o "any"

    Returns:
        dict con informazioni sulla correlazione
    """
    s1 = normalize_symbol(symbol1)
    s2 = normalize_symbol(symbol2)

    if s1 == s2:
        return {
            "correlated": True,
            "type": "same",
            "strength": "perfect",
            "coefficient": 1.0
        }

    # Combina tutti i dizionari di correlazione
    all_correlations = {
        **FOREX_CORRELATIONS,
        **INDEX_CORRELATIONS,
        **COMMODITY_CORRELATIONS,
        **CRYPTO_CORRELATIONS,
        **FUTURES_CORRELATIONS
    }

    for corr_strength, pairs in all_correlations.items():
        for pair in pairs:
            if (s1 == pair[0] and s2 == pair[1]) or (s1 == pair[1] and s2 == pair[0]):
                strength = corr_strength.split('_')[1]  # strong, medium
                corr_type = corr_strength.split('_')[0]  # positive, negative

                if correlation_type != "any" and corr_type != correlation_type:
                    continue

                coefficient = 0.9 if strength == "strong" else 0.6
                if corr_type == "negative":
                    coefficient = -coefficient

                return {
                    "correlated": True,
                    "type": corr_type,
                    "strength": strength,
                    "coefficient": coefficient
                }

    # Controlla correlazioni inverse (es. EURUSD vs USDEUR)
    if len(s1) == 6 and len(s2) == 6:
        # Controlla se sono coppie forex inverse
        if s1[:3] == s2[3:] and s1[3:] == s2[:3]:
            return {
                "correlated": True,
                "type": "inverse_pair",
                "strength": "perfect",
                "coefficient": -1.0
            }

    return {
        "correlated": False,
        "type": None,
        "strength": None,
        "coefficient": 0.0
    }


def get_correlated_instruments(symbol):
    """Restituisce una lista di strumenti correlati a quello dato"""
    s = normalize_symbol(symbol)
    correlated = []

    all_correlations = {
        **FOREX_CORRELATIONS,
        **INDEX_CORRELATIONS,
        **COMMODITY_CORRELATIONS,
        **CRYPTO_CORRELATIONS,
        **FUTURES_CORRELATIONS
    }

    for corr_strength, pairs in all_correlations.items():
        for pair in pairs:
            if s == pair[0]:
                correlated.append({
                    "symbol": pair[1],
                    "correlation": corr_strength
                })
            elif s == pair[1]:
                correlated.append({
                    "symbol": pair[0],
                    "correlation": corr_strength
                })

    return correlated
