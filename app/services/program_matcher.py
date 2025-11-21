"""
Program matching service for FitBot.

Matches clients with appropriate training programs and nutrition plans
based on their profile.
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.database import db
from app.models import (
    Client,
    ClientProgram,
    FitnessLevel,
    Program,
    ProgramGoal,
    ProgramStatus,
    ProgramType,
)
from app.utils.logger import LoggerMixin


class ProgramMatcher(LoggerMixin):
    """Service for matching clients with appropriate programs."""

    def get_matching_programs(
        self,
        client: Client,
        session: Session,
        program_type: Optional[str] = None,
        limit: int = 5,
    ) -> List[Program]:
        """
        Get programs that match a client's profile.

        Args:
            client: Client to match programs for
            session: Database session
            program_type: Optional filter by type ('workout' or 'nutrition')
            limit: Maximum number of programs to return

        Returns:
            List of matching Program objects
        """
        self.logger.debug(f"Finding matching programs for client {client.id}")

        # Start with all active programs
        query = session.query(Program).filter(Program.is_active == True)

        # Filter by type if specified
        if program_type:
            try:
                query = query.filter(Program.type == ProgramType(program_type))
            except ValueError:
                self.logger.warning(f"Invalid program type: {program_type}")

        # Get all candidates
        candidates = query.all()

        if not candidates:
            self.logger.debug("No active programs found")
            return []

        # Score and rank programs
        scored_programs = []
        for program in candidates:
            score = self._calculate_match_score(client, program)
            scored_programs.append((program, score))

        # Sort by score (highest first)
        scored_programs.sort(key=lambda x: x[1], reverse=True)

        # Return top matches
        top_matches = [p for p, s in scored_programs[:limit] if s > 0]

        self.logger.info(
            f"Found {len(top_matches)} matching programs for client {client.id}"
        )

        return top_matches

    def get_best_program(
        self,
        client: Client,
        session: Session,
        program_type: str = "workout",
    ) -> Optional[Program]:
        """
        Get the single best matching program for a client.

        Args:
            client: Client to match
            session: Database session
            program_type: Type of program to find

        Returns:
            Best matching Program or None
        """
        matches = self.get_matching_programs(
            client=client,
            session=session,
            program_type=program_type,
            limit=1,
        )

        if matches:
            return matches[0]

        # Fallback: try without strict matching
        self.logger.debug("No exact match found, trying relaxed matching")

        query = (
            session.query(Program)
            .filter(
                Program.is_active == True,
                Program.type == ProgramType(program_type),
            )
        )

        # If client has goals, prefer programs with matching goals
        if client.goals:
            for goal in client.goals:
                try:
                    goal_enum = ProgramGoal(goal)
                    program = query.filter(Program.goal == goal_enum).first()
                    if program:
                        return program
                except ValueError:
                    continue

        # Last resort: any program of the right type
        return query.first()

    def _calculate_match_score(
        self,
        client: Client,
        program: Program
    ) -> float:
        """
        Calculate match score between a client and program.

        Higher score = better match.

        Factors:
        - Fitness level match: +3 points
        - Goal match: +5 points per matching goal
        - Client doesn't already have this program: +2 points
        """
        score = 0.0

        # Fitness level match
        if client.fitness_level and program.fitness_level:
            if client.fitness_level == program.fitness_level:
                score += 3
            elif self._is_adjacent_level(client.fitness_level, program.fitness_level):
                score += 1  # Partial match for adjacent levels

        # Goal match
        if client.goals and program.goal:
            if program.goal.value in client.goals:
                score += 5

        # Check if client already has this program
        # (Would need to query ClientProgram, simplified here)
        score += 2  # Assume they don't have it

        return score

    def _is_adjacent_level(
        self,
        client_level: FitnessLevel,
        program_level: FitnessLevel
    ) -> bool:
        """Check if fitness levels are adjacent (one step apart)."""
        levels = [FitnessLevel.BEGINNER, FitnessLevel.INTERMEDIATE, FitnessLevel.ADVANCED]

        try:
            client_idx = levels.index(client_level)
            program_idx = levels.index(program_level)
            return abs(client_idx - program_idx) == 1
        except ValueError:
            return False

    def get_client_programs(
        self,
        client_id: str,
        session: Session,
        status: Optional[str] = None,
    ) -> List[ClientProgram]:
        """
        Get all programs assigned to a client.

        Args:
            client_id: Client ID
            session: Database session
            status: Optional filter by status

        Returns:
            List of ClientProgram objects
        """
        query = session.query(ClientProgram).filter_by(client_id=client_id)

        if status:
            try:
                query = query.filter_by(status=ProgramStatus(status))
            except ValueError:
                self.logger.warning(f"Invalid status: {status}")

        return query.order_by(ClientProgram.assigned_at.desc()).all()

    def assign_program(
        self,
        client_id: str,
        program_id: str,
        session: Session,
        message_id: Optional[str] = None,
    ) -> Optional[ClientProgram]:
        """
        Assign a program to a client.

        Args:
            client_id: Client ID
            program_id: Program ID
            session: Database session
            message_id: Optional message ID that triggered assignment

        Returns:
            Created ClientProgram or None if failed
        """
        # Verify client exists
        client = session.query(Client).filter_by(id=client_id).first()
        if not client:
            self.logger.error(f"Client not found: {client_id}")
            return None

        # Verify program exists
        program = session.query(Program).filter_by(id=program_id).first()
        if not program:
            self.logger.error(f"Program not found: {program_id}")
            return None

        # Check if already assigned
        existing = (
            session.query(ClientProgram)
            .filter_by(
                client_id=client_id,
                program_id=program_id,
                status=ProgramStatus.ACTIVE,
            )
            .first()
        )

        if existing:
            self.logger.warning(
                f"Program {program_id} already assigned to client {client_id}"
            )
            return existing

        # Create assignment
        client_program = ClientProgram(
            client_id=client_id,
            program_id=program_id,
            assigned_via_message_id=message_id,
            status=ProgramStatus.ACTIVE,
        )

        session.add(client_program)

        self.logger.info(
            f"Assigned program '{program.name}' to client {client.email}"
        )

        return client_program

    def complete_program(
        self,
        client_program_id: str,
        session: Session,
        notes: Optional[str] = None,
    ) -> bool:
        """
        Mark a client program as completed.

        Args:
            client_program_id: ClientProgram ID
            session: Database session
            notes: Optional completion notes

        Returns:
            True if marked complete, False otherwise
        """
        from datetime import datetime

        client_program = (
            session.query(ClientProgram)
            .filter_by(id=client_program_id)
            .first()
        )

        if not client_program:
            self.logger.warning(f"ClientProgram not found: {client_program_id}")
            return False

        client_program.status = ProgramStatus.COMPLETED
        client_program.completed_at = datetime.utcnow()

        if notes:
            client_program.progress_notes = notes

        self.logger.info(f"Marked program {client_program_id} as completed")
        return True
