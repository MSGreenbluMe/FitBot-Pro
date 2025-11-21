"""
Demo mode services for FitBot.

Provides simulated Gmail and AI services for demonstration purposes.
"""

import random
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4

from app.utils.logger import LoggerMixin


# Sample demo emails that simulate real client communication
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
    },
    {
        "sender_name": "Tomáš Baláž",
        "sender_email": "tomas.balaz@example.com",
        "subject": "Nový klient - otázky",
        "body": """Dobrý deň,

som Tomáš, mám 35 rokov. Kedysi som cvičil ale posledné 3 roky som nič nerobil.
Vážim 95 kg pri výške 175 cm. Chcel by som sa vrátiť do formy, hlavne schudnúť
a nabrať nejakú kondíciu.

Máte voľné termíny? Koľko to stojí?

S pozdravom,
Tomáš Baláž""",
        "is_new_client": True,
    },
]

# Sample AI responses for demo mode
DEMO_RESPONSES = {
    "new_client": [
        """Ahoj {name}! 💪

Teší ma, že si sa rozhodol začať! Som Janko a rád ti pomôžem dostať sa do formy.

Na základe toho čo píšeš, pripravím ti program na mieru. Ešte by som potreboval vedieť:
- Koľkokrát týždenne vieš trénovať?
- Máš prístup do posilňovne alebo chceš cvičiť doma?
- Máš nejaké zdravotné obmedzenia alebo zranenia?

Keď mi to napíšeš, hneď sa do toho pustíme! 🚀""",
        """Ahoj {name}! 💪

Super že si sa ozval! Rád ťa budem sprevádzať na ceste k lepšej forme.

Tvoje ciele sú reálne a dosiahnuteľné. Potreboval by som ešte pár info:
- Ako často vieš trénovať? (ideálne 3x týždenne)
- Preferuješ posilňovňu alebo domáce cvičenie?
- Je niečo čo by som mal vedieť? (zranenia, obmedzenia)

Ozvi sa a ideme na to! 💪""",
    ],
    "question": [
        """Ahoj {name}!

Dobrá otázka! Pre nábor svalovej hmoty je ideálne trénovať 3-4x týždenne.
2x týždenne je fajn na udržanie, ale pre rast svalov potrebuješ vyššiu frekvenciu.

Odporúčam ti prejsť na 3x týždenne - napríklad pondelok, streda, piatok.
Medzi tréningami potrebujú svaly regeneráciu.

Chceš aby som ti upravil tréningový plán? 💪""",
        """Ahoj {name}!

Rád ti poradím. {answer}

Ak máš ďalšie otázky, neváhaj sa ozvať! 👍""",
    ],
    "urgent": [
        """Ahoj {name}!

Ďakujem že si mi hneď napísal. Pri bolesti kolena je dôležité byť opatrný!

⚠️ Moja rada: Urob si pauzu od tréningu a ak bolesť pretrváva, určite navštív ortopéda.
Bez vyšetrenia by som ti neodporúčal pokračovať v cvičení.

Môžeš si medzitým prikladať ľad (15-20 min) a vyhnúť sa záťaži.

Daj mi vedieť ako to dopadne u doktora a potom upravíme tréning! 🙏""",
    ],
    "feedback": [
        """Ahoj {name}! 😊

To ma veľmi teší! Super práca, 2 kg za 2 týždne je skvelý výsledok!

Drž sa toho a výsledky budú ešte lepšie. Ak budeš potrebovať niečo upraviť
alebo máš otázky, vždy sa ozvi.

Ide ti to! 💪🔥""",
    ],
}


class DemoGmailService(LoggerMixin):
    """Simulated Gmail service for demo mode."""

    def __init__(self):
        self._message_index = 0
        self._sent_emails: List[dict] = []

    def authenticate(self) -> bool:
        """Simulate authentication."""
        self.logger.info("[DEMO] Gmail authentication simulated")
        return True

    def get_unread_messages(self, max_results: int = 20) -> List[dict]:
        """Return next demo email."""
        if self._message_index >= len(DEMO_EMAILS):
            return []

        email = DEMO_EMAILS[self._message_index]
        self._message_index += 1

        return [{
            "id": f"demo-msg-{uuid4().hex[:8]}",
            "thread_id": f"demo-thread-{uuid4().hex[:8]}",
            "subject": email["subject"],
            "sender_email": email["sender_email"],
            "sender_name": email["sender_name"],
            "body": email["body"],
            "received_at": datetime.utcnow(),
        }]

    def mark_as_read(self, message_id: str) -> bool:
        """Simulate marking as read."""
        self.logger.debug(f"[DEMO] Marked message {message_id} as read")
        return True

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None,
        attachments: Optional[List[str]] = None,
        reply_to_message_id: Optional[str] = None,
    ) -> Optional[str]:
        """Simulate sending email."""
        message_id = f"demo-sent-{uuid4().hex[:8]}"

        self._sent_emails.append({
            "id": message_id,
            "to": to,
            "subject": subject,
            "body": body,
            "attachments": attachments,
            "sent_at": datetime.utcnow(),
        })

        self.logger.info(f"[DEMO] Email 'sent' to {to}: {subject}")
        return message_id

    def get_sent_emails(self) -> List[dict]:
        """Get list of sent emails (for demo display)."""
        return self._sent_emails

    def reset(self):
        """Reset demo state."""
        self._message_index = 0
        self._sent_emails = []


class DemoAIService(LoggerMixin):
    """Simulated AI service for demo mode."""

    def configure(self) -> bool:
        """Simulate configuration."""
        self.logger.info("[DEMO] Gemini AI configuration simulated")
        return True

    def generate_response(
        self,
        client_message: str,
        client_name: Optional[str] = None,
        client_goals: Optional[List[str]] = None,
        fitness_level: Optional[str] = None,
        previous_messages: Optional[List[dict]] = None,
        available_programs: Optional[List[dict]] = None,
        is_new_client: bool = False,
    ) -> Optional[str]:
        """Generate simulated response."""
        name = client_name or "kamarát"

        # Select response based on context
        if is_new_client:
            responses = DEMO_RESPONSES["new_client"]
        elif self._is_urgent(client_message):
            responses = DEMO_RESPONSES["urgent"]
        elif self._is_feedback(client_message):
            responses = DEMO_RESPONSES["feedback"]
        else:
            responses = DEMO_RESPONSES["question"]

        response = random.choice(responses)
        response = response.format(name=name.split()[0], answer="")

        self.logger.info(f"[DEMO] Generated response ({len(response)} chars)")
        return response.strip()

    def classify_intent(self, message: str, is_new_client: bool = False) -> str:
        """Classify message intent."""
        if is_new_client:
            return "new_client"
        if self._is_urgent(message):
            return "urgent"
        if self._is_feedback(message):
            return "feedback"
        return "question"

    def _is_urgent(self, message: str) -> bool:
        """Check for urgent keywords."""
        urgent_keywords = ["bolí", "bolesť", "zranenie", "urgent", "injury", "pain"]
        return any(kw in message.lower() for kw in urgent_keywords)

    def _is_feedback(self, message: str) -> bool:
        """Check for feedback keywords."""
        feedback_keywords = ["ďakujem", "vďaka", "super", "funguje", "spokojn"]
        return any(kw in message.lower() for kw in feedback_keywords)
