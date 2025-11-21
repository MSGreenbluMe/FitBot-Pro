#!/usr/bin/env python3
"""
FitBot Interactive Demo

A demonstration script showcasing FitBot's capabilities without requiring
real Gmail or Gemini API credentials.

Usage:
    python demo.py              # Run interactive demo
    python demo.py --auto       # Run automated demo (no interaction)
    python demo.py --reset      # Reset demo data
"""

import argparse
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

# Set demo environment
os.environ["ENVIRONMENT"] = "demo"


def clear_screen():
    """Clear terminal screen."""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title: str):
    """Print a formatted header."""
    width = 70
    print("\n" + "=" * width)
    print(f"  {title}".center(width))
    print("=" * width + "\n")


def print_box(content: str, title: str = ""):
    """Print content in a box."""
    lines = content.strip().split("\n")
    width = max(len(line) for line in lines) + 4
    width = max(width, len(title) + 4, 50)

    print("┌" + "─" * width + "┐")
    if title:
        print(f"│ {title:<{width-2}} │")
        print("├" + "─" * width + "┤")
    for line in lines:
        print(f"│ {line:<{width-2}} │")
    print("└" + "─" * width + "┘")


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


def run_demo():
    """Run the interactive demo."""
    from app.database import init_db, db
    from app.demo import DemoGmailService, DemoAIService, seed_demo_data
    from app.models import Client, Message, Program, MessageDirection
    from app.services.delay_scheduler import DelayScheduler

    # Initialize
    clear_screen()
    print_header("🏋️ FitBot - AI Fitness Trainer Mailbot Demo")

    print("Inicializujem demo prostredie...")
    init_db()
    seed_result = seed_demo_data()
    print(f"✓ Databáza pripravená")
    print(f"  - {seed_result['clients']} klientov")
    print(f"  - {seed_result['programs']} programov")
    print(f"  - {seed_result['messages']} správ v histórii")

    # Initialize demo services
    gmail = DemoGmailService()
    ai = DemoAIService()
    scheduler = DelayScheduler()

    gmail.authenticate()
    ai.configure()

    input("\n[Stlač ENTER pre pokračovanie...]")

    # Demo Flow
    demo_scenarios = [
        {
            "title": "1️⃣ NOVÝ KLIENT - Prvý kontakt",
            "description": "Peter Novák posiela prvý email. FitBot ho automaticky zaregistruje a odpovie.",
        },
        {
            "title": "2️⃣ OTÁZKA OD KLIENTA",
            "description": "Jana sa pýta na frekvenciu tréningu. AI generuje odpoveď s radou.",
        },
        {
            "title": "3️⃣ URGENTNÁ SPRÁVA - Zranenie",
            "description": "Martin hlási bolesť kolena. Systém detekuje urgentnosť a upozorní trénera.",
        },
        {
            "title": "4️⃣ POZITÍVNA SPÄTNÁ VÄZBA",
            "description": "Zuzana ďakuje za program. AI reaguje motivačne.",
        },
    ]

    for i, scenario in enumerate(demo_scenarios):
        clear_screen()
        print_header(scenario["title"])
        print(f"📋 {scenario['description']}\n")

        # Get demo email
        emails = gmail.get_unread_messages()
        if not emails:
            print("Žiadne ďalšie demo emaily.")
            break

        email = emails[0]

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
        is_new = "nový" in scenario["title"].lower() or "prvý" in scenario["description"].lower()
        intent = ai.classify_intent(email['body'], is_new_client=is_new)

        print(f"   • Klasifikácia: {intent.upper()}")

        # Check for client
        with db.session_scope() as session:
            client = session.query(Client).filter_by(email=email['sender_email']).first()
            if client:
                print(f"   • Klient: {client.name} (existujúci)")
            else:
                print(f"   • Klient: {email['sender_name']} (NOVÝ - vytváram profil)")

        # Generate response
        print()
        animate_thinking("AI generuje odpoveď", duration=1.5)

        response = ai.generate_response(
            client_message=email['body'],
            client_name=email['sender_name'],
            is_new_client=is_new,
        )

        # Calculate delay
        delay_time = scheduler.calculate_send_time(
            intent=intent,
            received_at=datetime.utcnow(),
        )
        delay_hours = (delay_time - datetime.utcnow()).total_seconds() / 3600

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

        # Simulate sending
        gmail.send_email(
            to=email['sender_email'],
            subject=f"Re: {email['subject']}",
            body=response,
        )

        if i < len(demo_scenarios) - 1:
            input("\n[ENTER pre ďalší scenár...]")

    # Summary
    clear_screen()
    print_header("📊 SÚHRN DEMO")

    print("✅ Spracované emaily:")
    for sent in gmail.get_sent_emails():
        print(f"   → {sent['to']}: {sent['subject']}")

    print("\n📈 Štatistiky:")
    with db.session_scope() as session:
        total_clients = session.query(Client).count()
        total_messages = session.query(Message).count()
        total_programs = session.query(Program).count()

        print(f"   • Klientov v CRM: {total_clients}")
        print(f"   • Správ v histórii: {total_messages}")
        print(f"   • Dostupných programov: {total_programs}")

    print("\n" + "=" * 70)
    print("  Demo ukončené! FitBot je pripravený na reálne nasadenie.")
    print("=" * 70)


def run_auto_demo():
    """Run automated demo without interaction."""
    from app.database import init_db, db
    from app.demo import DemoGmailService, DemoAIService, seed_demo_data
    from app.services.delay_scheduler import DelayScheduler

    print_header("🏋️ FitBot - Automated Demo")

    # Initialize
    print("Inicializujem...")
    init_db()
    seed_demo_data()

    gmail = DemoGmailService()
    ai = DemoAIService()
    scheduler = DelayScheduler()

    gmail.authenticate()
    ai.configure()

    print("\nSpracovávam demo emaily:\n")

    while True:
        emails = gmail.get_unread_messages()
        if not emails:
            break

        email = emails[0]
        print(f"📥 {email['sender_name']}: {email['subject']}")

        intent = ai.classify_intent(email['body'])
        response = ai.generate_response(
            client_message=email['body'],
            client_name=email['sender_name'],
            is_new_client=(intent == "new_client"),
        )

        delay = scheduler.calculate_send_time(intent=intent)
        hours = (delay - datetime.utcnow()).total_seconds() / 3600

        gmail.send_email(
            to=email['sender_email'],
            subject=f"Re: {email['subject']}",
            body=response,
        )

        print(f"   ↳ Intent: {intent}, Delay: {hours:.1f}h")
        print(f"   ↳ Response: {response[:60]}...")
        print()

    print("\n✅ Demo dokončené!")


def reset_demo():
    """Reset demo data."""
    from app.database import init_db
    from app.demo.seed_data import clear_demo_data, seed_demo_data

    print("Resetujem demo dáta...")
    init_db()
    clear_demo_data()
    seed_demo_data()
    print("✅ Demo dáta resetované!")


def main():
    parser = argparse.ArgumentParser(description="FitBot Interactive Demo")
    parser.add_argument("--auto", action="store_true", help="Run automated demo")
    parser.add_argument("--reset", action="store_true", help="Reset demo data")

    args = parser.parse_args()

    if args.reset:
        reset_demo()
    elif args.auto:
        run_auto_demo()
    else:
        run_demo()


if __name__ == "__main__":
    main()
