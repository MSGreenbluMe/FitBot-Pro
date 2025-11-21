"""
Gemini AI service for FitBot.

Provides AI-powered response generation using Google's Gemini API.
"""

from typing import Dict, List, Optional

import google.generativeai as genai

from app.config import config
from app.utils.logger import LoggerMixin


class AIService(LoggerMixin):
    """Gemini AI API wrapper service."""

    def __init__(self):
        self._model = None
        self._configured = False

    def configure(self) -> bool:
        """
        Configure the Gemini API client.

        Returns:
            True if configuration successful, False otherwise
        """
        try:
            api_key = config.gemini_api_key
            if not api_key:
                self.logger.error("GEMINI_API_KEY not configured")
                return False

            genai.configure(api_key=api_key)

            # Initialize model with safety settings
            safety_settings = [
                {
                    "category": "HARM_CATEGORY_HARASSMENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_HATE_SPEECH",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
            ]

            generation_config = {
                "temperature": config.ai_temperature,
                "top_p": 0.9,
                "max_output_tokens": config.ai_max_tokens,
            }

            self._model = genai.GenerativeModel(
                model_name=config.ai_model,
                generation_config=generation_config,
                safety_settings=safety_settings,
            )

            self._configured = True
            self.logger.info(f"Gemini AI configured with model: {config.ai_model}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to configure Gemini AI: {e}")
            return False

    @property
    def model(self):
        """Get the configured Gemini model."""
        if not self._configured:
            self.configure()
        return self._model

    def generate_response(
        self,
        client_message: str,
        client_name: Optional[str] = None,
        client_goals: Optional[List[str]] = None,
        fitness_level: Optional[str] = None,
        previous_messages: Optional[List[Dict]] = None,
        available_programs: Optional[List[Dict]] = None,
        is_new_client: bool = False,
    ) -> Optional[str]:
        """
        Generate a response to a client message.

        Args:
            client_message: The client's email message
            client_name: Client's name (if known)
            client_goals: List of client's fitness goals
            fitness_level: Client's fitness level
            previous_messages: List of previous messages for context
            available_programs: List of available programs to recommend
            is_new_client: Whether this is a new client

        Returns:
            Generated response text or None if failed
        """
        try:
            # Build the system prompt
            system_prompt = self._build_system_prompt(
                client_name=client_name,
                client_goals=client_goals,
                fitness_level=fitness_level,
                previous_messages=previous_messages,
                available_programs=available_programs,
                is_new_client=is_new_client,
            )

            # Combine system prompt with client message
            full_prompt = f"{system_prompt}\n\nKLIENTOVA SPRÁVA:\n{client_message}\n\nTVOJA ODPOVEĎ:"

            self.logger.debug(f"Generating response for message: {client_message[:100]}...")

            # Generate response
            response = self.model.generate_content(full_prompt)

            if not response or not response.text:
                self.logger.warning("Empty response from Gemini API")
                return None

            generated_text = response.text.strip()

            # Validate response
            if not self._validate_response(generated_text):
                self.logger.warning("Response validation failed")
                return None

            self.logger.info(f"Generated response ({len(generated_text)} chars)")
            return generated_text

        except Exception as e:
            self.logger.error(f"Failed to generate response: {e}")
            return None

    def _build_system_prompt(
        self,
        client_name: Optional[str] = None,
        client_goals: Optional[List[str]] = None,
        fitness_level: Optional[str] = None,
        previous_messages: Optional[List[Dict]] = None,
        available_programs: Optional[List[Dict]] = None,
        is_new_client: bool = False,
    ) -> str:
        """Build the system prompt for the AI model."""

        trainer_name = config.trainer_name
        emoji_usage = config.emoji_usage
        language = config.language
        max_words = config.max_response_words

        # Language-specific settings
        if language == "sk":
            lang_instructions = "Odpovede píš po slovensky."
        elif language == "cs":
            lang_instructions = "Odpovede píš po česky."
        else:
            lang_instructions = "Write responses in English."

        # Emoji instructions
        emoji_map = {
            "none": "Nepoužívaj žiadne emoji.",
            "minimal": "Používaj emoji minimálne (max 1 na správu).",
            "moderate": "Používaj emoji umiernene (2-3 na správu).",
            "high": "Môžeš používať viac emoji pre priateľský tón.",
        }
        emoji_instructions = emoji_map.get(emoji_usage, emoji_map["moderate"])

        # Base prompt
        prompt = f"""Ty si fitness tréner {trainer_name}.

TVOJ ŠTÝL:
- Priateľský ale profesionálny
- Motivačný, pozitívny prístup
- Používaš občas fitness slang
- Odpovede sú stručné (max {max_words} slov), nie romány
- Nikdy nesľubuješ nereálne výsledky
- Vždy sa pýtaš na detaily ak potrebuješ viac info
- {lang_instructions}
- {emoji_instructions}

DÔLEŽITÉ PRAVIDLÁ:
- NIKDY neodpovedaj na medicínske otázky - odporuč návštevu lekára
- Ak nevieš odpoveď, pýtaj sa na viac informácií
- Neodporúčaj konkrétne suplementy bez znalosti zdravotného stavu
- Buď prirodzený, ako keby si písal kamarátovi
"""

        # Add client context
        if client_name:
            prompt += f"\nKLIENT:\nMeno: {client_name}\n"
        else:
            prompt += "\nKLIENT:\nMeno: (neznáme)\n"

        if client_goals:
            goals_str = ", ".join(self._translate_goals(client_goals))
            prompt += f"Ciele: {goals_str}\n"
        else:
            prompt += "Ciele: (nezadané)\n"

        if fitness_level:
            level_str = self._translate_fitness_level(fitness_level)
            prompt += f"Fitness level: {level_str}\n"
        else:
            prompt += "Fitness level: (nezadaný)\n"

        # Add conversation history
        if previous_messages:
            prompt += "\nPREDOŠLÉ SPRÁVY (pre kontext):\n"
            for msg in previous_messages[-5:]:  # Last 5 messages
                direction = "Klient" if msg.get("direction") == "inbound" else "Tréner"
                body = msg.get("body", "")[:200]  # Truncate long messages
                prompt += f"[{direction}]: {body}\n"

        # Add available programs
        if available_programs:
            prompt += "\nDOSTUPNÉ PROGRAMY (môžeš ponúknuť ak je vhodné):\n"
            for prog in available_programs[:5]:  # Max 5 programs
                prompt += f"- {prog.get('name', 'Program')}: {prog.get('description', '')[:100]}\n"

        # Special instructions for new clients
        if is_new_client:
            prompt += """
ŠPECIÁLNE INŠTRUKCIE (nový klient):
- Privítaj klienta teplo
- Predstav sa
- Spýtaj sa na základné info:
  * Skúsenosti s cvičením (začiatočník, intermediate, advanced)
  * Ciele (chudnutie, nábor svalov, kondícia, zdravie)
  * Zdravotné obmedzenia alebo zranenia
  * Ako často môže trénovať
"""

        return prompt

    def _translate_goals(self, goals: List[str]) -> List[str]:
        """Translate goal codes to readable text."""
        translations = {
            "lose_weight": "schudnúť",
            "build_muscle": "nabrať svalovú hmotu",
            "maintain": "udržať formu",
            "endurance": "zlepšiť kondíciu",
        }
        return [translations.get(g, g) for g in goals]

    def _translate_fitness_level(self, level: str) -> str:
        """Translate fitness level to readable text."""
        translations = {
            "beginner": "začiatočník",
            "intermediate": "pokročilý",
            "advanced": "skúsený",
        }
        return translations.get(level, level)

    def _validate_response(self, response: str) -> bool:
        """
        Validate generated response.

        Checks for:
        - Not empty
        - Not too long
        - No inappropriate content markers
        """
        if not response:
            return False

        # Check length (approximate word count)
        word_count = len(response.split())
        if word_count > config.max_response_words * 1.5:  # Allow some flexibility
            self.logger.warning(f"Response too long: {word_count} words")
            return False

        # Check for potential AI artifacts
        artifacts = [
            "[RESPONSE]",
            "[END]",
            "As an AI",
            "I'm an AI",
            "language model",
        ]
        for artifact in artifacts:
            if artifact.lower() in response.lower():
                self.logger.warning(f"Response contains AI artifact: {artifact}")
                return False

        return True

    def classify_intent(self, message: str, is_new_client: bool = False) -> str:
        """
        Classify the intent of a client message.

        Args:
            message: The client's message
            is_new_client: Whether this is a new client

        Returns:
            Intent classification: 'new_client', 'question', 'followup', 'urgent', 'feedback'
        """
        if is_new_client:
            return "new_client"

        # Check for urgent keywords
        urgent_keywords = config.urgent_keywords
        message_lower = message.lower()

        for keyword in urgent_keywords:
            if keyword.lower() in message_lower:
                return "urgent"

        # Simple heuristics for other intents
        feedback_keywords = ["ďakujem", "vďaka", "super", "funguje", "pomohlo", "spokojný"]
        if any(kw in message_lower for kw in feedback_keywords):
            return "feedback"

        # Default to question
        return "question"
