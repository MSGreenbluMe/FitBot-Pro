"""
Input validation utilities for FitBot.

Provides validation functions for email addresses, configuration, and data.
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional


def validate_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if valid, False otherwise
    """
    if not email:
        return False

    # Basic email regex pattern
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_config(config: dict) -> List[str]:
    """
    Validate configuration dictionary.

    Args:
        config: Configuration dictionary to validate

    Returns:
        List of validation errors (empty if valid)
    """
    errors = []

    # Required sections
    required_sections = ["app", "email", "ai", "database"]
    for section in required_sections:
        if section not in config:
            errors.append(f"Missing required section: {section}")

    # App validation
    if "app" in config:
        if not config["app"].get("name"):
            errors.append("app.name is required")
        if config["app"].get("environment") not in ["development", "production"]:
            errors.append("app.environment must be 'development' or 'production'")

    # Email validation
    if "email" in config:
        email_addr = config["email"].get("address", "")
        if email_addr and not validate_email(email_addr):
            errors.append(f"Invalid email address: {email_addr}")

        poll_interval = config["email"].get("poll_interval_minutes", 5)
        if not isinstance(poll_interval, int) or poll_interval < 1:
            errors.append("email.poll_interval_minutes must be a positive integer")

    # AI validation
    if "ai" in config:
        valid_models = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
        model = config["ai"].get("model", "")
        if model and model not in valid_models:
            errors.append(f"ai.model must be one of: {', '.join(valid_models)}")

        temperature = config["ai"].get("temperature", 0.7)
        if not isinstance(temperature, (int, float)) or not 0 <= temperature <= 2:
            errors.append("ai.temperature must be between 0 and 2")

    # Database validation
    if "database" in config:
        db_type = config["database"].get("type", "")
        if db_type not in ["sqlite", "postgresql"]:
            errors.append("database.type must be 'sqlite' or 'postgresql'")

    return errors


def validate_client_data(data: dict) -> List[str]:
    """
    Validate client data for creation/update.

    Args:
        data: Client data dictionary

    Returns:
        List of validation errors (empty if valid)
    """
    errors = []

    # Email is required
    if "email" in data:
        if not validate_email(data["email"]):
            errors.append("Invalid email address format")

    # Weight validation
    if "weight_kg" in data and data["weight_kg"] is not None:
        try:
            weight = float(data["weight_kg"])
            if not 20 <= weight <= 500:
                errors.append("Weight must be between 20 and 500 kg")
        except (ValueError, TypeError):
            errors.append("Weight must be a number")

    # Height validation
    if "height_cm" in data and data["height_cm"] is not None:
        try:
            height = float(data["height_cm"])
            if not 50 <= height <= 300:
                errors.append("Height must be between 50 and 300 cm")
        except (ValueError, TypeError):
            errors.append("Height must be a number")

    # Age validation
    if "age" in data and data["age"] is not None:
        try:
            age = int(data["age"])
            if not 5 <= age <= 120:
                errors.append("Age must be between 5 and 120")
        except (ValueError, TypeError):
            errors.append("Age must be an integer")

    # Fitness level validation
    valid_levels = ["beginner", "intermediate", "advanced"]
    if "fitness_level" in data and data["fitness_level"]:
        if data["fitness_level"] not in valid_levels:
            errors.append(f"Fitness level must be one of: {', '.join(valid_levels)}")

    # Goals validation
    valid_goals = ["lose_weight", "build_muscle", "maintain", "endurance"]
    if "goals" in data and data["goals"]:
        if isinstance(data["goals"], list):
            for goal in data["goals"]:
                if goal not in valid_goals:
                    errors.append(f"Invalid goal: {goal}. Must be one of: {', '.join(valid_goals)}")
        else:
            errors.append("Goals must be a list")

    # Status validation
    valid_statuses = ["active", "inactive", "paused"]
    if "status" in data and data["status"]:
        if data["status"] not in valid_statuses:
            errors.append(f"Status must be one of: {', '.join(valid_statuses)}")

    # Tier validation
    valid_tiers = ["basic", "standard", "premium"]
    if "tier" in data and data["tier"]:
        if data["tier"] not in valid_tiers:
            errors.append(f"Tier must be one of: {', '.join(valid_tiers)}")

    return errors


def validate_program_data(data: dict) -> List[str]:
    """
    Validate program data for creation/update.

    Args:
        data: Program data dictionary

    Returns:
        List of validation errors (empty if valid)
    """
    errors = []

    # Name is required
    if not data.get("name"):
        errors.append("Program name is required")

    # Type validation
    valid_types = ["workout", "nutrition"]
    if "type" in data:
        if data["type"] not in valid_types:
            errors.append(f"Program type must be one of: {', '.join(valid_types)}")
    else:
        errors.append("Program type is required")

    # File path validation
    if not data.get("file_path"):
        errors.append("Program file path is required")
    elif data.get("file_path"):
        file_path = Path(data["file_path"])
        if not file_path.suffix.lower() in [".pdf"]:
            errors.append("Program file must be a PDF")

    # Duration validation
    if "duration_weeks" in data and data["duration_weeks"] is not None:
        try:
            duration = int(data["duration_weeks"])
            if not 1 <= duration <= 52:
                errors.append("Duration must be between 1 and 52 weeks")
        except (ValueError, TypeError):
            errors.append("Duration must be an integer")

    # Fitness level validation
    valid_levels = ["beginner", "intermediate", "advanced"]
    if "fitness_level" in data and data["fitness_level"]:
        if data["fitness_level"] not in valid_levels:
            errors.append(f"Fitness level must be one of: {', '.join(valid_levels)}")

    # Goal validation
    valid_goals = ["lose_weight", "build_muscle", "maintain", "endurance"]
    if "goal" in data and data["goal"]:
        if data["goal"] not in valid_goals:
            errors.append(f"Goal must be one of: {', '.join(valid_goals)}")

    return errors


def sanitize_string(text: str, max_length: Optional[int] = None) -> str:
    """
    Sanitize string input by removing potentially dangerous characters.

    Args:
        text: Input string
        max_length: Maximum allowed length (None for no limit)

    Returns:
        Sanitized string
    """
    if not text:
        return ""

    # Remove null bytes and control characters (except newlines and tabs)
    sanitized = "".join(
        char for char in text
        if char in "\n\t" or (ord(char) >= 32 and ord(char) != 127)
    )

    # Trim whitespace
    sanitized = sanitized.strip()

    # Apply max length
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]

    return sanitized
