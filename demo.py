#!/usr/bin/env python3
"""
FitBot Interactive Demo

A demonstration script showcasing FitBot's capabilities without requiring
real Gmail or Gemini API credentials.

Usage:
    python demo.py              # Run interactive demo
    python demo.py --auto       # Run automated demo (no interaction)
"""

import argparse
import os
import sys
import time
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

# Set demo environment before any imports
os.environ["ENVIRONMENT"] = "demo"
os.environ["DEMO_MODE"] = "1"


def clear_screen():
    """Clear terminal screen."""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title: str):
    """Print a formatted header."""
    width = 70
    print("\n" + "=" * width)
    print(f"  {title}".center(width))
    print("=" * width + "\n")


def print_email(direction: str, sender: str, subject: str, body: str, delay: str = ""):
    """Print formatted email."""
    icon = "📥" if direction == "inbound" else "📤"
    label = "PRIJATÝ EMAIL" if direction == "inbound" else "ODOSLANÝ EMAIL"

    if delay:
        label += f" (delay: {delay})"

    print(f"\n{icon} {label}")
    print("─" * 60)
    print(f"Od: {sender}")
    print(f"Predmet: {subject}")
    print("─" * 60)
    print(body.strip())
    print("─" * 60)


def animate_thinking(message: str = "Generujem odpoveď", duration: float = 2.0):
    """Show animated thinking indicator."""
    chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    start = time.time()
    i = 0

    while time.time() - start < duration:
        print(f"\r{chars[i % len(chars)]} {message}...", end="", flush=True)
        time.sleep(0.1)
        i += 1

    print(f"\r✓ {message}... Hotovo!    ")


# Demo data
DEMO_EMAILS = [
    {
        "sender_name": "Peter Novák",
        "sender_email": "peter.novak@example.com",
        "subject": "Chcem začať cvičiť",
        "body": """Ahoj,

volám sa Peter a chcel by som začať cvičiť. Mám 28 rokov, vážim 85 kg a meriam 180 cm.
Nikdy som poriadne necvičil, som úplný začiatočník. Chcel by som hlavne schudnúť
a zlepšiť si kondíciu.

Môžeš mi pomôcť?

Peter""",
        "is_new_client": True,
        "intent": "new_client",
    },
    {
        "sender_name": "Jana Kováčová",
        "sender_email": "jana.kovacova@example.com",
        "subject": "Otázka k tréningu",
        "body": """Ahoj Janko,

mám otázku - koľko krát týždenne by som mala trénovať ak chcem nabrať svalovú hmotu?
Momentálne chodím 2x týždenne ale neviem či to stačí.

Ďakujem za radu!
Jana""",
        "is_new_client": False,
        "intent": "question",
    },
    {
        "sender_name": "Martin Horváth",
        "sender_email": "martin.horvath@example.com",
        "subject": "Bolí ma koleno",
        "body": """Ahoj,

po včerajšom tréningu ma dosť bolí koleno. Robil som drepdy a niečo sa mi tam stalo.
Čo mám robiť? Je to dosť urgentné, bolí to aj pri chôdzi.

Martin""",
        "is_new_client": False,
        "intent": "urgent",
    },
    {
        "sender_name": "Zuzana Tóthová",
        "sender_email": "zuzana.tothova@example.com",
        "subject": "Ďakujem za program!",
        "body": """Ahoj Janko!

Len ti chcem napísať že ten 4-týždňový program je super! Už som v druhom týždni
a cítim sa oveľa lepšie. Energia mi stúpla a už som zhodila 2 kg.

Ďakujem!
Zuzka""",
        "is_new_client": False,
        "intent": "feedback",
    },
]

DEMO_RESPONSES = {
    "new_client": """Ahoj {name}! 💪

Teší ma, že si sa rozhodol začať! Som Janko a rád ti pomôžem dostať sa do formy.

Na základe toho čo píšeš, pripravím ti program na mieru. Ešte by som potreboval vedieť:
- Koľkokrát týždenne vieš trénovať?
- Máš prístup do posilňovne alebo chceš cvičiť doma?
- Máš nejaké zdravotné obmedzenia alebo zranenia?

Keď mi to napíšeš, hneď sa do toho pustíme! 🚀""",

    "question": """Ahoj {name}!

Dobrá otázka! Pre nábor svalovej hmoty je ideálne trénovať 3-4x týždenne.
2x týždenne je fajn na udržanie, ale pre rast svalov potrebuješ vyššiu frekvenciu.

Odporúčam ti prejsť na 3x týždenne - napríklad pondelok, streda, piatok.
Medzi tréningami potrebujú svaly regeneráciu.

Chceš aby som ti upravil tréningový plán? 💪""",

    "urgent": """Ahoj {name}!

Ďakujem že si mi hneď napísal. Pri bolesti kolena je dôležité byť opatrný!

⚠️ Moja rada: Urob si pauzu od tréningu a ak bolesť pretrváva, určite navštív ortopéda.
Bez vyšetrenia by som ti neodporúčal pokračovať v cvičení.

Môžeš si medzitým prikladať ľad (15-20 min) a vyhnúť sa záťaži.

Daj mi vedieť ako to dopadne u doktora a potom upravíme tréning! 🙏""",

    "feedback": """Ahoj {name}! 😊

To ma veľmi teší! Super práca, 2 kg za 2 týždne je skvelý výsledok!

Drž sa toho a výsledky budú ešte lepšie. Ak budeš potrebovať niečo upraviť
alebo máš otázky, vždy sa ozvi.

Ide ti to! 💪🔥""",
}

DELAY_CONFIG = {
    "new_client": {"min": 2, "max": 6},
    "question": {"min": 4, "max": 24},
    "urgent": {"min": 0.5, "max": 2},
    "feedback": {"min": 6, "max": 12},
}


def calculate_delay(intent: str) -> float:
    """Calculate simulated delay in hours."""
    config = DELAY_CONFIG.get(intent, {"min": 4, "max": 24})
    return random.uniform(config["min"], config["max"])


def generate_response(email: dict) -> str:
    """Generate demo response."""
    intent = email["intent"]
    name = email["sender_name"].split()[0]
    template = DEMO_RESPONSES.get(intent, DEMO_RESPONSES["question"])
    return template.format(name=name)


# Simple SQLite database for demo stats
def init_demo_db():
    """Initialize demo database."""
    db_path = Path("data/database")
    db_path.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path / "demo.db"))
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS demo_stats (
            id INTEGER PRIMARY KEY,
            emails_processed INTEGER DEFAULT 0,
            clients_created INTEGER DEFAULT 0,
            responses_sent INTEGER DEFAULT 0,
            last_run TEXT
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM demo_stats")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO demo_stats (emails_processed, clients_created) VALUES (0, 0)")

    conn.commit()
    return conn


def run_demo():
    """Run the interactive demo."""
    clear_screen()
    print_header("🏋️ FitBot - AI Fitness Trainer Mailbot Demo")

    print("Inicializujem demo prostredie...")
    conn = init_demo_db()
    print("✓ Demo databáza pripravená")

    # Demo stats
    existing_clients = ["jana.kovacova@example.com", "martin.horvath@example.com", "zuzana.tothova@example.com"]
    new_clients = []
    sent_responses = []

    input("\n[Stlač ENTER pre pokračovanie...]")

    # Process each demo email
    demo_scenarios = [
        ("1️⃣ NOVÝ KLIENT - Prvý kontakt", "Peter Novák posiela prvý email. FitBot ho automaticky zaregistruje a odpovie."),
        ("2️⃣ OTÁZKA OD KLIENTA", "Jana sa pýta na frekvenciu tréningu. AI generuje odpoveď s radou."),
        ("3️⃣ URGENTNÁ SPRÁVA - Zranenie", "Martin hlási bolesť kolena. Systém detekuje urgentnosť a upozorní trénera."),
        ("4️⃣ POZITÍVNA SPÄTNÁ VÄZBA", "Zuzana ďakuje za program. AI reaguje motivačne."),
    ]

    for i, (title, description) in enumerate(demo_scenarios):
        email = DEMO_EMAILS[i]

        clear_screen()
        print_header(title)
        print(f"📋 {description}\n")

        # Show incoming email
        print_email(
            direction="inbound",
            sender=f"{email['sender_name']} <{email['sender_email']}>",
            subject=email['subject'],
            body=email['body'],
        )

        input("\n[ENTER pre spracovanie emailu...]")

        # Process email
        print("\n🔄 Spracovávam email...")
        time.sleep(0.5)

        # Classify intent
        intent = email["intent"]
        print(f"   • Klasifikácia: {intent.upper()}")

        # Check for client
        if email["sender_email"] in existing_clients:
            print(f"   • Klient: {email['sender_name']} (existujúci)")
        else:
            print(f"   • Klient: {email['sender_name']} (NOVÝ - vytváram profil)")
            new_clients.append(email["sender_email"])

        # Generate response
        print()
        animate_thinking("AI generuje odpoveď", duration=1.5)

        response = generate_response(email)
        delay_hours = calculate_delay(intent)

        print(f"\n⏰ Delay: {delay_hours:.1f} hodín")
        if intent == "urgent":
            print("   ⚠️ URGENT: Skrátený delay + notifikácia trénerovi!")

        input("\n[ENTER pre zobrazenie odpovede...]")

        # Show response
        print_email(
            direction="outbound",
            sender="Janko Tréner <trener@fitbot.sk>",
            subject=f"Re: {email['subject']}",
            body=response,
            delay=f"{delay_hours:.1f}h",
        )

        sent_responses.append({
            "to": email["sender_email"],
            "subject": email["subject"],
        })

        if i < len(demo_scenarios) - 1:
            input("\n[ENTER pre ďalší scenár...]")

    # Summary
    clear_screen()
    print_header("📊 SÚHRN DEMO")

    print("✅ Spracované emaily:")
    for resp in sent_responses:
        print(f"   → {resp['to']}: Re: {resp['subject']}")

    print("\n📈 Štatistiky:")
    print(f"   • Emailov spracovaných: {len(DEMO_EMAILS)}")
    print(f"   • Nových klientov: {len(new_clients)}")
    print(f"   • Odpovedí vygenerovaných: {len(sent_responses)}")
    print(f"   • Urgentných správ: 1")

    print("\n📦 Dostupné programy v databáze:")
    programs = [
        "4-týždňový program na chudnutie (začiatočník)",
        "Budovanie svalov - Začiatočník",
        "Budovanie svalov - Pokročilý",
        "Kondičný program",
        "Jedálniček na chudnutie",
        "Jedálniček na nábor hmoty",
    ]
    for prog in programs:
        print(f"   • {prog}")

    conn.close()

    print("\n" + "=" * 70)
    print("  Demo ukončené! FitBot je pripravený na reálne nasadenie.")
    print("=" * 70)
    print("\nPre reálne nasadenie potrebuješ:")
    print("  1. Gmail API credentials (config/credentials.json)")
    print("  2. Gemini API key (v .env súbore)")
    print("  3. Spustiť: python -m app.main")


def run_auto_demo():
    """Run automated demo without interaction."""
    print_header("🏋️ FitBot - Automated Demo")

    print("Spracovávam demo emaily:\n")

    for email in DEMO_EMAILS:
        print(f"📥 {email['sender_name']}: {email['subject']}")

        intent = email["intent"]
        response = generate_response(email)
        delay = calculate_delay(intent)

        print(f"   ↳ Intent: {intent}, Delay: {delay:.1f}h")
        print(f"   ↳ Response: {response[:60]}...")
        print()

    print("\n✅ Demo dokončené!")
    print("\n📊 Štatistiky:")
    print(f"   • Emailov: {len(DEMO_EMAILS)}")
    print(f"   • Nových klientov: 1")
    print(f"   • Urgentných: 1")


def main():
    parser = argparse.ArgumentParser(description="FitBot Interactive Demo")
    parser.add_argument("--auto", action="store_true", help="Run automated demo")

    args = parser.parse_args()

    if args.auto:
        run_auto_demo()
    else:
        run_demo()


if __name__ == "__main__":
    main()
