#!/usr/bin/env python3
"""
FitBot Streamlit Demo

Interactive web-based demo for presenting FitBot capabilities.

Usage:
    streamlit run streamlit_demo.py
"""

import streamlit as st
import time
import random
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="FitBot Demo",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        padding: 1rem;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .email-box {
        background-color: #f8f9fa;
        border-left: 4px solid #667eea;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .response-box {
        background-color: #e8f5e9;
        border-left: 4px solid #4caf50;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .urgent-box {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 1rem;
        border-radius: 5px;
    }
    .stat-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    .intent-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: bold;
    }
    .intent-new { background-color: #e3f2fd; color: #1976d2; }
    .intent-question { background-color: #f3e5f5; color: #7b1fa2; }
    .intent-urgent { background-color: #ffebee; color: #c62828; }
    .intent-feedback { background-color: #e8f5e9; color: #2e7d32; }
</style>
""", unsafe_allow_html=True)

# Demo data
DEMO_EMAILS = [
    {
        "id": 1,
        "sender_name": "Peter Novák",
        "sender_email": "peter.novak@example.com",
        "subject": "Chcem začať cvičiť",
        "body": """Ahoj,

volám sa Peter a chcel by som začať cvičiť. Mám 28 rokov, vážim 85 kg a meriam 180 cm.
Nikdy som poriadne necvičil, som úplný začiatočník. Chcel by som hlavne schudnúť
a zlepšiť si kondíciu.

Môžeš mi pomôcť?

Peter""",
        "intent": "new_client",
        "intent_label": "Nový klient",
        "delay_range": (2, 6),
    },
    {
        "id": 2,
        "sender_name": "Jana Kováčová",
        "sender_email": "jana.kovacova@example.com",
        "subject": "Otázka k tréningu",
        "body": """Ahoj Janko,

mám otázku - koľko krát týždenne by som mala trénovať ak chcem nabrať svalovú hmotu?
Momentálne chodím 2x týždenne ale neviem či to stačí.

Ďakujem za radu!
Jana""",
        "intent": "question",
        "intent_label": "Otázka",
        "delay_range": (4, 24),
    },
    {
        "id": 3,
        "sender_name": "Martin Horváth",
        "sender_email": "martin.horvath@example.com",
        "subject": "Bolí ma koleno",
        "body": """Ahoj,

po včerajšom tréningu ma dosť bolí koleno. Robil som drepdy a niečo sa mi tam stalo.
Čo mám robiť? Je to dosť urgentné, bolí to aj pri chôdzi.

Martin""",
        "intent": "urgent",
        "intent_label": "Urgentné",
        "delay_range": (0.5, 2),
    },
    {
        "id": 4,
        "sender_name": "Zuzana Tóthová",
        "sender_email": "zuzana.tothova@example.com",
        "subject": "Ďakujem za program!",
        "body": """Ahoj Janko!

Len ti chcem napísať že ten 4-týždňový program je super! Už som v druhom týždni
a cítim sa oveľa lepšie. Energia mi stúpla a už som zhodila 2 kg.

Ďakujem!
Zuzka""",
        "intent": "feedback",
        "intent_label": "Spätná väzba",
        "delay_range": (6, 12),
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

PROGRAMS = [
    {"name": "4-týždňový program na chudnutie", "level": "Začiatočník", "type": "Workout"},
    {"name": "Budovanie svalov - Začiatočník", "level": "Začiatočník", "type": "Workout"},
    {"name": "Budovanie svalov - Pokročilý", "level": "Pokročilý", "type": "Workout"},
    {"name": "Kondičný program", "level": "Začiatočník", "type": "Workout"},
    {"name": "Jedálniček na chudnutie", "level": "Všetky", "type": "Nutrition"},
    {"name": "Jedálniček na nábor hmoty", "level": "Pokročilý", "type": "Nutrition"},
]

# Initialize session state
if 'processed_emails' not in st.session_state:
    st.session_state.processed_emails = []
if 'current_email_idx' not in st.session_state:
    st.session_state.current_email_idx = 0
if 'show_response' not in st.session_state:
    st.session_state.show_response = False
if 'processing' not in st.session_state:
    st.session_state.processing = False


def get_intent_badge(intent: str, label: str) -> str:
    """Get HTML for intent badge."""
    return f'<span class="intent-badge intent-{intent}">{label}</span>'


def generate_response(email: dict) -> str:
    """Generate demo response."""
    name = email["sender_name"].split()[0]
    template = DEMO_RESPONSES.get(email["intent"], DEMO_RESPONSES["question"])
    return template.format(name=name)


def calculate_delay(email: dict) -> float:
    """Calculate delay in hours."""
    min_h, max_h = email["delay_range"]
    return round(random.uniform(min_h, max_h), 1)


def main():
    # Header
    st.markdown('<div class="main-header">🏋️ FitBot - AI Fitness Trainer Mailbot</div>', unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        st.header("📊 Dashboard")

        # Stats
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Spracované", len(st.session_state.processed_emails))
        with col2:
            urgent_count = len([e for e in st.session_state.processed_emails if e.get("intent") == "urgent"])
            st.metric("Urgentné", urgent_count)

        st.divider()

        # Programs
        st.subheader("📦 Dostupné programy")
        for prog in PROGRAMS:
            st.caption(f"• {prog['name']}")

        st.divider()

        # Reset button
        if st.button("🔄 Reset Demo", use_container_width=True):
            st.session_state.processed_emails = []
            st.session_state.current_email_idx = 0
            st.session_state.show_response = False
            st.rerun()

        st.divider()
        st.caption("FitBot v1.0 | Demo Mode")

    # Main content
    if st.session_state.current_email_idx >= len(DEMO_EMAILS):
        # All emails processed - show summary
        st.success("✅ Všetky demo emaily spracované!")

        st.header("📊 Súhrn")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Emailov", len(DEMO_EMAILS))
        with col2:
            st.metric("Nových klientov", 1)
        with col3:
            st.metric("Odpovedí", len(st.session_state.processed_emails))
        with col4:
            st.metric("Urgentných", 1)

        st.divider()

        st.subheader("📧 Spracované emaily")
        for email in st.session_state.processed_emails:
            with st.expander(f"📨 {email['sender_name']}: {email['subject']}"):
                st.write(f"**Intent:** {email['intent_label']}")
                st.write(f"**Delay:** {email['delay']}h")
                st.text_area("Odpoveď:", email['response'], height=200, disabled=True)

        return

    # Current email
    email = DEMO_EMAILS[st.session_state.current_email_idx]

    # Progress
    progress = st.session_state.current_email_idx / len(DEMO_EMAILS)
    st.progress(progress, text=f"Email {st.session_state.current_email_idx + 1} z {len(DEMO_EMAILS)}")

    # Two columns layout
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("📥 Prichádzajúci email")

        st.markdown(f"""
        <div class="email-box">
            <strong>Od:</strong> {email['sender_name']} &lt;{email['sender_email']}&gt;<br>
            <strong>Predmet:</strong> {email['subject']}<br>
            <hr style="margin: 10px 0;">
            <pre style="white-space: pre-wrap; font-family: inherit;">{email['body']}</pre>
        </div>
        """, unsafe_allow_html=True)

        # Process button
        if not st.session_state.show_response:
            if st.button("🔄 Spracovať email", type="primary", use_container_width=True):
                st.session_state.processing = True
                st.rerun()

    with col_right:
        st.subheader("🤖 FitBot spracovanie")

        if st.session_state.processing:
            # Show processing animation
            with st.spinner("Analyzujem email..."):
                time.sleep(0.5)

            st.success(f"✓ Klasifikácia: **{email['intent_label']}**")

            with st.spinner("Generujem AI odpoveď..."):
                time.sleep(1)

            st.session_state.processing = False
            st.session_state.show_response = True
            st.rerun()

        if st.session_state.show_response:
            # Show classification
            intent_html = get_intent_badge(email['intent'], email['intent_label'])
            st.markdown(f"**Klasifikácia:** {intent_html}", unsafe_allow_html=True)

            # Calculate delay
            delay = calculate_delay(email)

            if email['intent'] == 'urgent':
                st.markdown("""
                <div class="urgent-box">
                    ⚠️ <strong>URGENT:</strong> Skrátený delay + notifikácia trénerovi!
                </div>
                """, unsafe_allow_html=True)

            st.metric("⏰ Naplánovaný delay", f"{delay} hodín")

            # Response
            response = generate_response(email)

            st.markdown("**📤 Vygenerovaná odpoveď:**")
            st.markdown(f"""
            <div class="response-box">
                <strong>Od:</strong> Janko Tréner &lt;trener@fitbot.sk&gt;<br>
                <strong>Predmet:</strong> Re: {email['subject']}<br>
                <hr style="margin: 10px 0;">
                <pre style="white-space: pre-wrap; font-family: inherit;">{response}</pre>
            </div>
            """, unsafe_allow_html=True)

            # Save to processed
            if email['id'] not in [e['id'] for e in st.session_state.processed_emails]:
                st.session_state.processed_emails.append({
                    'id': email['id'],
                    'sender_name': email['sender_name'],
                    'subject': email['subject'],
                    'intent': email['intent'],
                    'intent_label': email['intent_label'],
                    'delay': delay,
                    'response': response,
                })

            # Next button
            if st.button("➡️ Ďalší email", type="primary", use_container_width=True):
                st.session_state.current_email_idx += 1
                st.session_state.show_response = False
                st.rerun()


if __name__ == "__main__":
    main()
