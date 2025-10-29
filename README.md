# 🛡️ Savius Guardian

Sistema di rilevamento violazioni per prop firm di trading futures.

## Descrizione

Savius Guardian è un'applicazione web con AI che analizza automaticamente lo storico delle operazioni di trading durante la fase di valutazione dei trader, identificando violazioni delle regole come:

- **HFT (High Frequency Trading)**: Operazioni troppo ravvicinate nel tempo
- **Hedging**: Posizioni opposte su strumenti uguali o correlati
- **Grid Trading**: Pattern ripetitivi nei prezzi o nelle quantità
- **Cambio IP**: Utilizzo di IP diversi (non permesso)

## Caratteristiche

- ✅ Parsing automatico dei dati incollati (supporta CSV, TSV, formati tabulari)
- ✅ Algoritmi di rilevamento avanzati per ogni tipo di violazione
- ✅ Dashboard interattiva con visualizzazione risultati
- ✅ Score di rischio per ogni categoria (0-100)
- ✅ Analisi AI opzionale con Claude per raccomandazioni dettagliate
- ✅ Supporto per futures (NQ, ES, YM, RTY, ecc.)

## Requisiti

- Python 3.8+
- pip
- Browser moderno (Chrome, Firefox, Edge)

## Installazione

### 1. Installa le dipendenze Python

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configura le variabili d'ambiente (opzionale)

Copia `.env.example` in `.env` e aggiungi la tua API key di Anthropic se vuoi abilitare l'analisi AI:

```bash
cp .env.example .env
```

Modifica `.env`:
```
ANTHROPIC_API_KEY=your_actual_api_key_here
PORT=5000
DEBUG=True
```

**Nota**: L'API key è opzionale. Il sistema funziona anche senza analisi AI.

### 3. Avvia il server

```bash
cd backend
python app.py
```

Il server sarà disponibile su `http://localhost:5000`

### 4. Apri l'applicazione

Apri il browser e vai su `http://localhost:5000`

## Utilizzo

1. **Incolla i dati**: Copia i dati delle operazioni dal tuo sistema e incollali nell'area di testo
2. **Configura opzioni**: Modifica le soglie di rilevamento se necessario
3. **Analizza**: Clicca su "Analizza Dati"
4. **Rivedi risultati**: Esamina il report con:
   - Score di rischio complessivo
   - Stato finale (APPROVATO / RIFIUTATO / RICHIEDE REVISIONE)
   - Dettagli di ogni categoria di violazione
   - Lista completa delle violazioni trovate
   - Analisi AI (se abilitata)

## Formato Dati

I dati devono includere almeno queste colonne:

- **#** o **ID**: Identificativo univoco del trade
- **Simbolo**: Strumento tradato (es. /NQZ25:XCME)
- **Ora eseuzione**: Timestamp di esecuzione
- **Tipo ordine**: Tipo di ordine (Limit, Market, Stop, ecc.)
- **Stato**: Stato dell'ordine (Eseguiti, Cancelled, ecc.)
- **Prezzo esecuzione**: Prezzo di esecuzione
- **Qta eseguita**: Quantità eseguita (positiva per long, negativa per short)
- **IP**: Indirizzo IP utilizzato

Formato supportato: TSV (separato da tab), CSV, o formato tabulare con spazi.

## Configurazione Avanzata

### Soglie di Rilevamento

Puoi modificare le soglie direttamente nell'interfaccia:

- **HFT - Secondi minimi tra trade**: Tempo minimo richiesto tra due operazioni (default: 5)
- **HFT - Max trade per minuto**: Numero massimo di trade permessi in un minuto (default: 10)
- **Hedging - Finestra temporale**: Minuti entro cui cercare posizioni opposte (default: 60)
- **Grid - Lunghezza minima pattern**: Numero minimo di trade per considerare un pattern (default: 3)

### Analisi AI

Per abilitare l'analisi AI con Claude:

1. Ottieni una API key da [Anthropic Console](https://console.anthropic.com/)
2. Aggiungi la key nel file `.env`
3. Spunta "Abilita Analisi AI" nell'interfaccia

L'AI fornirà:
- Valutazione finale (APPROVATO/RIFIUTATO/RICHIEDE REVISIONE)
- Score di rischio complessivo
- Analisi dettagliata delle violazioni
- Raccomandazioni specifiche

## Struttura del Progetto

```
savius-guardian/
├── backend/
│   ├── app.py                 # Server Flask
│   ├── requirements.txt       # Dipendenze Python
│   ├── analyzer/
│   │   ├── parser.py         # Parser dati
│   │   ├── hft_detector.py   # Rilevatore HFT
│   │   ├── hedging_detector.py # Rilevatore Hedging
│   │   ├── grid_detector.py  # Rilevatore Grid
│   │   ├── ip_detector.py    # Rilevatore IP
│   │   └── ai_agent.py       # Agent AI
│   └── utils/
│       └── correlations.py   # Correlazioni strumenti
├── frontend/
│   ├── index.html            # Interfaccia web
│   ├── styles.css            # Stili
│   └── app.js                # Logica frontend
├── .env.example              # Template variabili ambiente
└── README.md                 # Questo file
```

## API Endpoints

### `POST /api/analyze`

Analizza i dati di trading.

**Body**:
```json
{
  "data": "string con dati tabulari",
  "options": {
    "hft_min_seconds": 5,
    "hft_max_per_minute": 10,
    "hedging_time_window": 60,
    "grid_min_pattern": 3,
    "allow_ip_change": false,
    "enable_ai_analysis": false
  }
}
```

**Response**:
```json
{
  "success": true,
  "summary": { ... },
  "detection_results": {
    "hft": { ... },
    "hedging": { ... },
    "grid": { ... },
    "ip": { ... }
  },
  "quick_summary": { ... },
  "ai_analysis": { ... }
}
```

### `GET /api/health`

Controlla lo stato del sistema.

### `GET /api/config`

Ottieni la configurazione disponibile.

## Aggiornare le Correlazioni

Per aggiungere nuovi strumenti correlati, modifica `backend/utils/correlations.py`:

```python
# Aggiungi correlazioni per futures
FUTURES_CORRELATIONS = {
    "positive_strong": [
        ("NQ", "ES"),  # Nasdaq e S&P500
        ("YM", "ES"),  # Dow e S&P500
    ],
    "negative_strong": [
        ("VX", "ES"),  # VIX e S&P500
    ],
}
```

## Troubleshooting

### Il server non si avvia

- Verifica che tutte le dipendenze siano installate: `pip install -r backend/requirements.txt`
- Controlla che la porta 5000 non sia già in uso

### L'AI non funziona

- Verifica di aver impostato `ANTHROPIC_API_KEY` nel file `.env`
- Controlla che la key sia valida su [Anthropic Console](https://console.anthropic.com/)

### I dati non vengono parsati

- Verifica che i dati includano l'header con i nomi delle colonne
- Assicurati che le colonne richieste siano presenti
- Prova a usare il separatore tab (TSV) per migliori risultati

## Supporto

Per problemi o domande, contatta il team Savius.

## Licenza

© 2024 Savius - Prop Firm Trading. Tutti i diritti riservati.
