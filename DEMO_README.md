# FitBot Demo - Návod na spustenie

## 🌟 Streamlit Web Demo (Odporúčané pre prezentácie!)

Najlepšia možnosť pre prezentácie - interaktívna webová aplikácia.

```bash
# Nainštaluj streamlit
pip install streamlit

# Spusti demo
streamlit run streamlit_demo.py
```

Otvorí sa prehliadač na `http://localhost:8501` s:
- Pekným UI s progress barom
- Sidebar s dashboardom a štatistikami
- Krok-po-kroku spracovanie emailov
- Farebné zvýraznenie urgentných správ

---

## Rýchly štart - CLI Demo

Demo režim nevyžaduje Gmail ani Gemini API - všetko je simulované.

### 1. Príprava prostredia

```bash
# Vytvor virtuálne prostredie
python3 -m venv venv

# Aktivuj ho
source venv/bin/activate    # Linux/Mac
# alebo
venv\Scripts\activate       # Windows

# Nainštaluj závislosti
pip install -r requirements.txt
```

### 2. Spustenie interaktívneho dema

```bash
python demo.py
```

Toto spustí interaktívnu prezentáciu, kde:
- Uvidíš simulované prichádzajúce emaily od klientov
- FitBot automaticky klasifikuje typ správy
- AI vygeneruje odpoveď v štýle trénera
- Zobrazí sa vypočítaný delay (2-48 hodín)
- Email sa "odošle" (simulovane)

### 3. Automatické demo (bez interakcie)

```bash
python demo.py --auto
```

Spracuje všetky demo emaily automaticky - vhodné pre rýchlu ukážku.

### 4. Reset demo dát

```bash
python demo.py --reset
```

---

## Demo scenáre

Demo obsahuje 4 typické scenáre:

| # | Scenár | Popis |
|---|--------|-------|
| 1 | Nový klient | Peter posiela prvý email, FitBot ho zaregistruje |
| 2 | Otázka | Jana sa pýta na frekvenciu tréningu |
| 3 | Urgentná správa | Martin hlási bolesť kolena - prioritné spracovanie |
| 4 | Spätná väzba | Zuzana ďakuje za program |

---

## Čo demo ukazuje

1. **Automatická registrácia klientov**
   - Nový email = nový klient v CRM

2. **AI odpovede v štýle trénera**
   - Priateľský, motivačný tón
   - Slovenčina s emoji

3. **Inteligentné delaye**
   - Nový klient: 2-6 hodín
   - Bežná otázka: 4-24 hodín
   - Urgentná správa: 30 min - 2 hodiny

4. **Detekcia urgencie**
   - Kľúčové slová: "bolí", "zranenie", "urgent"
   - Alert pre trénera

5. **CRM databáza**
   - História komunikácie
   - Profily klientov
   - Priradené programy

---

## Reálne nasadenie

Pre reálne použitie potrebuješ:

1. **Gmail API credentials**
   ```bash
   # Ulož credentials.json do config/
   cp your-credentials.json config/credentials.json
   ```

2. **Gemini API key**
   ```bash
   # Vytvor .env súbor
   cp .env.example .env
   # Pridaj svoj API kľúč
   GEMINI_API_KEY=your_api_key_here
   ```

3. **Spusť FitBot**
   ```bash
   python -m app.main
   ```

---

## Otázky pre prezentáciu

**Q: Ako rýchlo FitBot odpovie?**
A: Závisí od typu správy. Urgentné do 2h, bežné otázky 4-24h, aby to pôsobilo prirodzene.

**Q: Čo ak AI nevie odpoveď?**
A: Pýta sa na viac informácií namiesto vymýšľania. Pri medicínskych otázkach odporučí lekára.

**Q: Môže tréner editovať odpovede?**
A: Áno, v plnej verzii je web dashboard kde vidí queue a môže upraviť pred odoslaním.

**Q: Koľko to stojí?**
A: Gemini API je ~€0.01-0.02 za email. Gmail API je zadarmo.

---

## Štruktúra projektu

```
FitBot-Pro/
├── app/
│   ├── services/           # Hlavné služby
│   │   ├── gmail_service.py    # Gmail integrácia
│   │   ├── ai_service.py       # Gemini AI
│   │   ├── email_monitor.py    # Monitoring emailov
│   │   └── delay_scheduler.py  # Výpočet delays
│   ├── models.py           # Databázové modely
│   └── demo/               # Demo komponenty
├── config/
│   └── config.yaml         # Konfigurácia
├── demo.py                 # Demo script
└── requirements.txt        # Závislosti
```

---

**Kontakt:** Pre otázky alebo pomoc s nasadením ma kontaktuj.
