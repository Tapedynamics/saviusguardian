# 🚀 Savius Guardian - Guida Rapida

## Avvio Veloce (3 passi)

### 1. Installa Dipendenze (prima volta sola)

```bash
cd backend
python -m pip install flask flask-cors pandas numpy anthropic python-dotenv
```

### 2. Avvia il Server

```bash
cd backend
python app.py
```

Vedrai:
```
╔═══════════════════════════════════════╗
║     SAVIUS GUARDIAN - Backend         ║
║   Sistema di Rilevamento Violazioni   ║
╚═══════════════════════════════════════╝

Server running on: http://localhost:5000
```

### 3. Apri il Browser

Vai su: **http://localhost:5000**

---

## 📝 Come Usare

1. **Copia i dati di trading** dal tuo sistema
   - IMPORTANTE: Includi la riga header con i nomi delle colonne!
   - Formato: TSV (separato da tab) o CSV

2. **Incolla nell'area di testo** sulla pagina web

3. **Configura le soglie** (opzionale):
   - HFT - Secondi minimi: 5
   - HFT - Max trade/minuto: 10
   - Hedging - Finestra temporale: 60 minuti
   - Grid - Pattern minimo: 3 trade

4. **Clicca "Analizza Dati"**

5. **Rivedi i risultati**:
   - Status complessivo (APPROVATO / RIFIUTATO / RICHIEDE REVISIONE)
   - Score di rischio (0-100)
   - Dettaglio per ogni categoria
   - Lista completa delle violazioni

---

## 🔑 Analisi AI (Opzionale)

Per abilitare l'analisi AI con Claude:

1. Ottieni API key da: https://console.anthropic.com/

2. Crea file `.env` nella cartella principale:
   ```
   ANTHROPIC_API_KEY=sk-ant-api...tua_key_qui
   PORT=5000
   DEBUG=True
   ```

3. Spunta "Abilita Analisi AI" nell'interfaccia

---

## ⚠️ Requisiti dei Dati

I dati DEVONO includere:
- ✅ **Header** (prima riga con nomi colonne)
- ✅ Colonna **Simbolo** (strumento tradato)
- ✅ Colonna **Ora eseuzione** (timestamp)
- ✅ Colonna **IP** (indirizzo IP)
- ✅ Colonna **Motivo** (per distinguere aperture/chiusure)

**Esempio Header:**
```
#    Simbolo    Ora inserimento    Ora eseuzione    Cancel time    Tipo ordine    Stato    Prezzo inserimento    Prezzo esecuzione    Quantità totale    Qta eseguita    Sorgente    Piattaforma    IP    Motivo
```

---

## 🐛 Troubleshooting

**Il server non si avvia?**
- Verifica che Python 3.8+ sia installato
- Installa di nuovo le dipendenze: `python -m pip install flask flask-cors pandas numpy anthropic python-dotenv`

**I dati non vengono parsati?**
- Assicurati di includere l'header (prima riga)
- Verifica che il separatore sia TAB
- Controlla che le colonne obbligatorie siano presenti

**L'AI non funziona?**
- Verifica di aver creato il file `.env` con la tua API key
- Controlla che la key sia valida su https://console.anthropic.com/

---

## 📞 Supporto

Per problemi tecnici, contatta il team Savius.

---

## 🎯 Cosa Rileva il Sistema

- **HFT**: Trade troppo ravvicinati (< 5 secondi) o troppi trade al minuto
- **Hedging**:
  - Posizioni opposte sullo stesso strumento SENZA chiusura
  - Long NQ + Short MNQ (hedging cross-strumento)
  - Long ES + Short MES
- **Grid Trading**: Pattern ripetitivi nei prezzi o quantità
- **IP Violations**: Utilizzo di IP diversi (VIETATO)

**NOTA**: Il sistema riconosce correttamente che:
- Trade con "Bracket" = chiusura automatica (non hedging)
- Trade con "Liquidation" = chiusura manuale (non hedging)
- +8 seguito da -8 su futures = apertura e chiusura (non hedging)
