"""
ImportManager class for handling data import operations via CSV input.

"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session
from sqlmodel import select

from mondey_backend.import_data.manager.data_manager import DataManager
from mondey_backend.import_data.utils import check_parent_exists
from mondey_backend.import_data.utils import parse_weeks
from mondey_backend.models.children import Child
from mondey_backend.models.milestones import Milestone
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.milestones import SuspiciousState
from mondey_backend.models.questions import ChildAnswer
from mondey_backend.models.questions import ChildQuestion
from mondey_backend.models.questions import UserAnswer
from mondey_backend.models.questions import UserQuestion
from mondey_backend.models.users import User
from mondey_backend.models.users import UserCreate
from mondey_backend.settings import app_settings
from mondey_backend.timezones import german_time_to_utc

from ...logging import logger


class ImportManager:
    """
    This class handles:
    1. Loading and parsing CSV data
    2. Importing additional data to the right existing question IDs and types (user/chld),
    including milestone data, and parsing the text format
    """

    def __init__(
        self,
        session: Session,
        user_session: AsyncSession,
        debug: bool = False,
        research_group_id: int | None = None,
    ):
        # Initialize DataManager
        self.data_manager: DataManager = DataManager(session, user_session, debug=debug)
        self.research_group_id = research_group_id or 0

        # Mappings
        self.child_parent_map: dict[str, int] = {}
        self.milestone_mapping: dict[str, int] = {}
        self.milestone_group_mapping: dict[int, int] = {}

        # Hardcoded mappings from the original code
        self.birth_year_mapping = {
            9: 2025,
            1: 2024,
            2: 2023,
            3: 2022,
            4: 2021,
            5: 2020,
            6: 2019,
            7: 2018,
            8: 2017,
        }

        self.birth_month_mapping = {
            1: 1,
            2: 2,
            3: 3,
            4: 4,
            5: 5,
            6: 6,
            7: 7,
            8: 8,
            9: 9,
            10: 10,
            11: 11,
            12: 12,
        }

        # Milestone group mappings
        self.milestone_group_id_map = {
            "GM": "2",  # Grobmotorik
            "HM": "1",  # Handmotorik
            "SE": "5",  # Soziale Entwicklung
            "SP": "4",  # Sprache
            "SV": "7",  # Schulische Vorläuferfertigkeiten
            "UZ": "6",  # Umgang mit inneren Zuständen
            "DE": "3",  # Denken
        }

        # Hardcoded mappings from hardcoded_additional_data_answer_saving.py
        self.age_of_birth_questions = ["Geburtsjahr", "Geburtsmonat"]
        self.eltern_questions = ["Mütter", "Väter", "Eltern", "Andere Verwandte"]
        self.eltern_question_variables = ["FP01", "FP02", "FP03", "FP04"]
        self.specific_fruhgeboren_week_questions = [
            "Fruhgeboren [01]",
            "Fruhgeboren? [01]",
        ]
        self.fruhbgeboren_and_teringeboren_variables = ["FK03", "FK04_01"]
        self.fruhgeboren_questions = [
            *self.specific_fruhgeboren_week_questions,
            "Termingeboren",
        ]
        self.younger_older_sibling_questions = [
            "Jüngere Geschwister",
            "Ältere Geschwister",
        ]
        # self.younger_older_sibling_variables = ["FK08_01", "FK08_02"] # these are the yes/no ones.
        self.younger_sibling_variable_count_answer_coding = "FK10"
        self.younger_older_sibling_variables = [
            "FK09",
            self.younger_sibling_variable_count_answer_coding,
        ]

        self.andere_diagnosed_question = "Andere Diagnosen: [01]"
        self.child_age_questions_labels = ["FK01", "FK02"]
        self.variables_to_ignore_with_reasons = {
            "FK08": "Needless younger sibling related yes/no question",
            "FK08_03": "Needless younger sibling related question",
        }

        self.gesundheit_variables = [
            "FK05_01",
            "FK05_02",
            "FK05_03",
            "FK05_04",
            "FK05_05",
            "FK05_06",
            "FK05_07",
            "FK06_01",
        ]

        self.andere_diagnosen_other_question_variable = "FK06_01"
        self.nationality_other_question_variable = "FE03_01"
        self.muttersprache_other_question_variable = "FE05_01"
        self.additional_answer_variables = [
            self.andere_diagnosen_other_question_variable,
            self.nationality_other_question_variable,
            self.muttersprache_other_question_variable,
        ]

        self.relevant_child_variables = [
            *self.fruhbgeboren_and_teringeboren_variables,
            *self.gesundheit_variables,
            self.andere_diagnosen_other_question_variable,
            "FK07",
            "FK11",
            "FK12",
            *self.younger_older_sibling_variables,
        ]

        self.relevant_user_variables = [
            *self.eltern_question_variables,
            "FE01",
            "FE08",
            "FE07",
            "FE06",
            "FE04",
            self.muttersprache_other_question_variable,
            self.nationality_other_question_variable,
        ]

        self.all_relevant_variables = [
            *self.relevant_user_variables,
            *self.relevant_child_variables,
        ]

        self.hardcoded_id_map = {
            # Variable names to the relevant ID...
            "FK05_01": 5,
            "FK05_02": 6,
            "FK05_03": 7,
            "FK05_04": 8,
            "FK05_05": 9,
            "FK05_06": 10,  # With additional answer "Andere Diagnosen: [01]"
            "FK05_07": 11,
            "FK07": 13,
            "FK09": 17,  # ignore FK08_01
            "FK10": 18,  # ignore FK08_02
            "FK11": 19,
            "FK12": 20,
            "FK03": 3,  # Related to questions 21 & 22
            "FK04_01": 4,  # Related to questions 21 & 22
            # User Questions mapped to numeric IDs
            "FE01": 2,
            "FP01": 13,  # Eltern giant question
            "FP02": 13,  # Eltern giant question
            "FP03": 13,  # Eltern giant question
            "FP04": 13,  # The "andere" option
            "FE08": 7,
            "FE07": 6,
            "FE06": 5,
            "FE04": 4,  # Muttersprache
            "FE05_01": 4,  # Muttersprache (andere option)
            "FE02": 3,  # Nationalität
            "FE03_01": 3,  # Nationalität (andere option)
        }

        self.hardcoded_other_answers = {
            self.andere_diagnosen_other_question_variable: "FK05_06",
            self.nationality_other_question_variable: "FE02",
            self.muttersprache_other_question_variable: "FE04",
        }

    def get_question_filled_in_to_parent(
        self, variable: str, debug_print: bool = False
    ) -> bool:
        """Check if a question is filled in by the parent."""
        # Hardcoded mapping based on CSV data specific to the survey as of April 2025
        is_to_parent_mapping = {
            "FE01": True,
            "FE02": True,
            "FE03_01": True,
            "FE04": True,
            "FE05_01": True,
            "FE06": True,
            "FE07": True,
            "FE08": True,
            "FK02": False,
            "FK03": False,
            "FK04_01": False,
            "FK05": False,
            "FK05_01": False,
            "FK05_02": False,
            "FK05_03": False,
            "FK05_04": False,
            "FK05_05": False,
            "FK05_06": False,
            "FK05_07": False,
            "FK06_01": False,
            "FK07": False,
            "FK08": False,
            "FK08_01": False,
            "FK08_02": False,
            "FK08_03": False,
            "FK09": False,
            "FK10": False,
            "FK11": False,
            "FK12": False,
            "FP01": True,
            "FP02": True,
            "FP03": True,
            "FP04": True,
            "FP05": True,
        }

        # Get the mapping for the variable, default to False if not found
        match_found = is_to_parent_mapping.get(variable, False)

        if debug_print:
            logger.debug(f"Is to parent variable {variable}: {match_found}")

        return match_found

    def get_question_filled_in_required(
        self, questions_df: pd.DataFrame, variable: str
    ) -> bool:
        """Check if a question is required."""
        # Original implementation always returns False
        return False

    def get_childs_parent_id(self, case_id: int) -> int:
        """Get the parent ID for a child."""
        child_name = f"Imported Child {case_id}"
        child_result = self.data_manager.session.execute(
            select(Child).where(Child.name == child_name)
        ).first()

        if child_result is not None:
            child = child_result[0]
            logger.debug(
                f"Found child: {child.id}, {child.name}, parent: {child.user_id} - for case ID: {case_id}"
            )
            return child.user_id
        else:
            logger.error(f"Child with ID {case_id} not found")
            raise ValueError(f"Child with ID {case_id} not found")

    async def create_parent_for_child(self, case_id: int) -> User:
        """Create a parent user for a child."""
        username = f"parent_of_{case_id}"
        email = f"{username}@artificialimporteddata.csv"

        user_create = UserCreate(
            email=email,
            password="$$$$testUser$$$$432hjdfioj3409lk",
            is_researcher=False,
            full_data_access=False,
            research_group_id=self.research_group_id,
        )

        # Hash the password
        hashed_password = "$$$$testUser$$$$432hjdfioj3409lk$$$$hashed$$$$"

        user = User(
            email=user_create.email,
            hashed_password=hashed_password,
            is_active=True,
            is_superuser=False,
            is_verified=False,
            is_researcher=False,
            full_data_access=False,
            research_group_id=self.research_group_id,
        )

        self.data_manager.user_session.add(user)
        await self.data_manager.user_session.flush()

        logger.info(
            f"Created parent for child ID: {case_id} with email: {user_create.email}"
        )
        return user

    async def generate_parents_for_children(
        self, child_ids: list[int]
    ) -> dict[str, int]:
        """Generate parents for children."""
        child_parent_map = {}
        try:
            for child_id in child_ids:
                existing_parent = await check_parent_exists(
                    self.data_manager.user_session, child_id
                )
                if existing_parent:
                    child_parent_map[str(child_id)] = existing_parent.id
                else:
                    parent = await self.create_parent_for_child(child_id)
                    logger.info(f"Created parent {parent.id} for child {child_id}")
                    child_parent_map[str(child_id)] = parent.id
        except Exception as e:
            logger.warning(e)
            await self.data_manager.user_session.rollback()

        logger.debug(f"Final child_parent_map: {child_parent_map}")
        self.child_parent_map = child_parent_map
        return child_parent_map

    def is_milestone(self, row: pd.Series) -> bool:
        """Check if a row represents a milestone."""
        var = row["VAR"]
        label = row["LABEL"]
        d_type = row.get("TYPE", "")
        input_type = row.get("INPUT", "")

        if not (isinstance(var, str) and "_" in var):
            return False
        if d_type != "ORDINAL":
            return False
        if input_type != "SCALE":
            return False
        if not label:
            return False
        return len(label) > 10

    def extract_milestone_prefix(self, text: str) -> str | None:
        """Extract the prefix from a milestone title."""
        if ":" in text:
            return text.split(":", 1)[0].strip()
        return None

    def clean_milestone_title(self, text: str) -> str:
        """Clean a milestone title."""
        if ":" in text:
            return text.split(":", 1)[1].strip()
        return text.strip()

    def create_answer(
        self,
        user_or_child_id: int,
        question_id: int,
        answer_text: str,
        set_only_additional_answer: bool = False,
        is_child_question: bool = True,
    ) -> tuple[bool, ChildAnswer | UserAnswer]:
        """Create an answer for a question."""
        logger.debug(f"Creating answer for question {question_id}: {answer_text}")
        logger.debug(f"{'Child question' if is_child_question else 'User question'}")

        # Postprocessing
        answer_text = answer_text.replace("&#44;", ",").replace("<tab>", " ")

        term_not_chosen = "nicht gewählt"
        term_not_chosen_encoded = "ausgew\\u00e4hlt"
        term_chosen = "ausgewählt"
        term_chosen_encoded = "ausgew\\u00e4hlt"
        if answer_text.strip(" ") in [
            term_chosen,
            term_chosen_encoded,
        ]:  # whole answer is Ja/Nein
            answer_text = answer_text.replace(term_chosen, "Ja").replace(
                term_chosen_encoded, "Ja"
            )
        elif answer_text.strip(" ") in [
            term_not_chosen,
            term_not_chosen_encoded,
        ]:  # again whole answer is Ja/Nein
            answer_text = answer_text.replace(term_not_chosen, "Nein").replace(
                term_chosen_encoded, "Nein"
            )

        if set_only_additional_answer:
            # It's not ideal to do this(keeping an update operation when we want to just create) but basically:
            # All Freetext answers are always after the "Other" option multi select answer
            # Updating said "Other" option "additional_answer" property is what frontend/the rest of the code expects
            # The "Other" option saves anyway. We could prevent the code from saving Other answers until it had the
            # additional answer, but that's a bit tricky to manage.
            # The below worked exactly as expected in the sample and additioanl data.
            # We only update the additional_answer property, so we can always know the "answer" property is 100% as imported
            query = (
                (
                    select(ChildAnswer)
                    .where(ChildAnswer.child_id == user_or_child_id)
                    .where(ChildAnswer.question_id == question_id)
                    .with_for_update(skip_locked=True)
                )
                if is_child_question
                else (
                    select(UserAnswer)
                    .where(UserAnswer.user_id == user_or_child_id)
                    .where(UserAnswer.question_id == question_id)
                    .with_for_update(skip_locked=True)
                )
            )

            existing_answer = self.data_manager.session.execute(
                query
            ).scalar_one_or_none()

            if existing_answer and answer_text is not None and answer_text != "":
                existing_answer.additional_answer = answer_text
                self.data_manager.session.add(existing_answer)
                return True, existing_answer

        try:
            logger.debug(f"Creating new answer: {answer_text}")
            # if set only additional answer it should look up the existing question tho? no
            # it needs a magical way to know what the "answer" should be for e.g. nationality question.

            new_answer: ChildAnswer | UserAnswer
            if is_child_question:
                new_answer = ChildAnswer(
                    child_id=user_or_child_id,
                    question_id=question_id,
                    answer=answer_text,
                    additional_answer=None,
                )
            else:
                new_answer = UserAnswer(
                    user_id=user_or_child_id,
                    question_id=question_id,
                    answer=answer_text,
                    additional_answer=None,
                )

            self.data_manager.session.add(new_answer)
            logger.debug(f"Added new answer: {new_answer}")
            return False, new_answer

        except Exception as e:
            logger.error(f"Error creating new answer: {e}")
            self.data_manager.session.rollback()
            raise

    def should_be_saved(self, variable: str) -> bool:
        """Check if a variable should be saved."""
        return variable in self.all_relevant_variables

    def process_special_answer(
        self,
        question_label: str,
        answer: str,
        variable: str,
        case_id: int,
        db_child_id: int,
    ) -> bool:
        """
        Process special answers that need custom handling.

        ``case_id`` identifies the imported case and ``db_child_id`` identifies
        the corresponding child row in the database.

        Returns:
            bool: True if the answer was processed, False otherwise
        """
        # Handle child age questions
        if variable in self.child_age_questions_labels:
            logger.debug("Age of birth case - skip, no need to save anything.")
            return True

        # Handle Eltern questions
        elif variable in self.eltern_question_variables:
            if variable == "FP03":  # Special Eltern overview
                logger.debug("(skipping general overall Eltern answer)")
                return True  # The specific minor ones which are not null will be saved instead

            logger.debug(
                f"Variable: {variable}, Question Label: {question_label}, "
                f"Was in eltern! So adding its answer: {answer}"
            )

            eltern_question_special_id = 13
            logger.debug(
                f"Using special Eltern question ID: {eltern_question_special_id}"
            )

            if answer is not None and len(answer) > 0:
                # Save parent answer for this question, only if it was actually filled out
                self.create_answer(
                    user_or_child_id=self.get_childs_parent_id(case_id),
                    question_id=eltern_question_special_id,
                    answer_text=answer,
                    set_only_additional_answer=False,
                    is_child_question=False,
                )
                return True

        # Handle Fruhgeboren/Termingeboren questions
        elif variable in self.fruhbgeboren_and_teringeboren_variables:
            # Termingeboren/Fruhgeboren = 3
            # Fruhgeboren [01] = 4 (Weeks only if the former is "Fruhgeboren")
            pregnancy_duration_question_id = 21
            incubator_weeks_question_id = 22
            pregnanacy_duration_answer = 41  # 41 weeks assumed if Termingeboren
            incubator_weeks = 0

            # For premature births, FK03 only indicates that the child was born
            # prematurely. FK04_01 contains the actual pregnancy duration, so
            # wait for that variable instead of saving the term-born defaults.
            if variable == "FK03" and answer != "Termingeboren":
                return True

            if variable == "FK04_01" and answer is not None and len(answer):
                # Parse weeks from the answer
                pregnanacy_duration_answer, incubator_weeks = parse_weeks(answer)

            # Create answers for pregnancy duration and incubator weeks
            self.create_answer(
                user_or_child_id=db_child_id,
                question_id=pregnancy_duration_question_id,
                answer_text=str(pregnanacy_duration_answer),
                set_only_additional_answer=False,
                is_child_question=True,
            )

            self.create_answer(
                user_or_child_id=db_child_id,
                question_id=incubator_weeks_question_id,
                answer_text=str(incubator_weeks),
                set_only_additional_answer=False,
                is_child_question=True,
            )

            return True

        # Handle younger/older sibling questions
        elif variable in self.younger_older_sibling_variables:
            relevant_question_id = (
                18
                if variable == self.younger_sibling_variable_count_answer_coding
                else 17
            )
            logger.debug(f"Setting special case younger siblings to: {answer}")

            self.create_answer(
                user_or_child_id=db_child_id,
                question_id=relevant_question_id,
                answer_text=answer
                if answer is not None and len(str(answer)) > 0
                else "0",
                set_only_additional_answer=False,
                is_child_question=True,
            )

            return True
        logger.debug(f"Not a special case variable: {question_label}")
        return False

    async def import_children_with_milestone_data(
        self, data_df
    ) -> int:  # Modified return type
        """Import children with milestone data.

        Returns:
            int: Number of children successfully imported
        """
        logger.info("Importing children with milestone data")
        children_imported = 0  # Counter for successfully imported children

        # Get all milestones
        milestone_query = select(Milestone)
        milestones = self.data_manager.session.exec(milestone_query).all()

        # Create mappings
        self.milestone_mapping = {}
        self.milestone_group_mapping = {}

        for milestone in milestones:
            if milestone.name:
                if milestone.id is None or milestone.group_id is None:
                    raise ValueError(
                        f"Milestone {milestone.name} must have an ID and group ID"
                    )
                self.milestone_mapping[milestone.name] = milestone.id
                self.milestone_group_mapping[milestone.id] = milestone.group_id

        # Generate parents for children
        child_ids = [row["CASE"] for _, row in data_df.iterrows()]
        print(f"There was ${len(child_ids)} children to import..")
        self.child_parent_map = await self.generate_parents_for_children(child_ids)

        # Process each row (child)
        for _, row in data_df.iterrows():
            child_id = row["CASE"]

            if str(row["FK01"]) == "-9" or str(row["FK02"]) == "-9":
                logger.warning(
                    f"Skipping child {child_id} who is missing essential birth month/year data"
                )
                continue
            logger.info(f"Checking if child case exists: {child_id}")
            child_name = f"Imported Child {child_id}"
            existing_child = self.data_manager.session.exec(
                select(Child).where(Child.name == child_name)
            ).first()
            if existing_child:
                logger.info(
                    f"Child with CASE ID {child_id} already exists, skipping creation"
                )
                continue  # Skip to next child
            try:
                # Get parent ID
                parent_id = self.child_parent_map[str(child_id)]

                # Create child
                child = Child(
                    name=f"Imported Child {child_id}",
                    birth_year=self.birth_year_mapping[int(row["FK01"])],
                    birth_month=self.birth_month_mapping[int(row["FK02"])],
                    user_id=parent_id,
                    has_image=False,
                )
                self.data_manager.session.add(child)
                self.data_manager.session.flush()
                if child.id is None:
                    raise ValueError("Imported child has no ID after flushing")
                logger.info(f"Created child with ID: {child.id}")

                # Create milestone answer session
                created_at = german_time_to_utc(
                    datetime.strptime(row["STARTED"], "%Y-%m-%d %H:%M:%S")
                )
                answer_session = MilestoneAnswerSession(
                    child_id=child.id,
                    user_id=parent_id,
                    expired=True,
                    included_in_statistics=False,
                    completed=True,
                    created_at=created_at,
                    completed_at=created_at
                    + app_settings.milestone_answer_session_duration,
                    suspicious_state=SuspiciousState.not_suspicious,
                )
                self.data_manager.session.add(answer_session)
                self.data_manager.session.flush()

                # Process each milestone column
                for column, milestone_id in self.milestone_mapping.items():
                    if column in row:
                        answer_value = row[column]

                        # Skip if not answered
                        if (
                            answer_value == "-9"
                            or answer_value == ""
                            or pd.isna(answer_value)
                            or str(answer_value).lower() == "nan"
                        ):
                            continue

                        # Convert and adjust answer
                        try:
                            answer_int = int(float(str(answer_value).strip()))
                            if 1 <= answer_int <= 4:
                                adjusted_answer = answer_int - 1

                                # Create milestone answer
                                milestone_answer = MilestoneAnswer(
                                    answer_session_id=answer_session.id,
                                    child_id=answer_session.child_id,
                                    milestone_id=milestone_id,
                                    milestone_group_id=self.milestone_group_mapping[
                                        milestone_id
                                    ],
                                    answer=adjusted_answer,
                                )
                                self.data_manager.session.add(milestone_answer)
                        except (ValueError, TypeError) as err:
                            raise ValueError(
                                f"Unable to save milestone {column} with value {answer_value}"
                            ) from err

                # Commit all milestone answers for this child
                self.data_manager.session.flush()
                children_imported += 1  # Increment counter on successful import

            except Exception as e:
                logger.error(f"Error importing child {child_id}: {e}")
                self.data_manager.session.rollback()
                # Continue with next child instead of failing entire import
                continue

        return children_imported

    def import_answers(self, data_df) -> None:
        """Import answers to questions."""
        logger.info("Importing answers to questions")

        labels_df = self.data_manager.load_labels_df()
        # Filter out milestones
        labels_df = labels_df.loc[(labels_df.index > 170) & (labels_df.index < 395)]

        questions_to_discard = ["FK01", "FK02"]  # Already assigned to each child
        total_answers = 0
        missing = 0

        # Get child mapping
        child_case_to_id_map = {}
        children = self.data_manager.session.exec(
            select(Child).where(Child.name.startswith("Imported Child "))
        ).all()

        for child in children:
            try:
                case_id = child.name.replace("Imported Child ", "")
                child_case_to_id_map[case_id] = child.id
            except Exception as e:
                logger.error(f"Error processing child name '{child.name}': {e}")

        # Process data into answers
        for _, child_row in data_df.iterrows():
            logger.debug(f"Processing child {child_row.get('CASE')}")
            case_id = str(child_row.get("CASE"))

            for _, label_row in (
                labels_df.groupby("Variable").first().reset_index().iterrows()
            ):
                if case_id not in child_case_to_id_map:
                    continue  # it always will be but to assure the typer for the create_answer functions
                db_child_id = child_case_to_id_map[case_id]
                if (
                    type(db_child_id) is not int
                ):  # this is to keep the type checker better; may be a better way to do this.
                    continue
                variable_type = label_row["Variable Type"]
                variable = label_row["Variable"]
                variable_label = label_row["Variable Label"]

                if variable_label in questions_to_discard:
                    continue

                # Skip variables not in hardcoded_id_map for additional data
                if (
                    variable not in self.hardcoded_id_map
                    and variable not in self.hardcoded_other_answers
                ):
                    continue

                response = child_row.get(variable)

                # Skip if no response or -9 (not answered)
                if pd.isna(response) or response == -9:
                    continue

                # Check if this is a special case that needs custom processing
                if self.should_be_saved(variable) and (
                    variable_type != "TEXT" or variable == "FK04_01"
                ):
                    if variable == "FK04_01":
                        # This free-text field is only applicable to premature
                        # births. It has no response-code entry in labels_df, so
                        # pass its raw value to parse_weeks.
                        term_response = child_row.get("FK03")
                        if str(term_response).strip() not in {"2", "2.0"}:
                            continue
                        answer = str(response)
                    else:
                        response_label = labels_df[
                            (labels_df["Variable"] == variable)
                            & (labels_df["Response Code"] == response)
                        ]

                        if response_label.empty:
                            continue  # No data entered

                        answer = (
                            response_label.iloc[0]["Response Label"]
                            if (
                                variable_type == "NOMINAL"
                                or variable_type == "ORDINAL"
                                or variable_type == "DICHOTOMOUS"
                            )
                            else response_label
                        )

                    # Process special answers (Eltern, Fruhgeboren, etc.)
                    have_acted_upon_question = self.process_special_answer(
                        question_label=variable_label,
                        answer=answer,
                        variable=variable,
                        case_id=child_row.get("CASE"),
                        db_child_id=db_child_id,
                    )

                    if have_acted_upon_question:
                        continue

                preserved_freetext_lookup_key = variable
                set_only_additional_answer = False

                # Check if this is an 'Andere' option
                if variable in self.hardcoded_other_answers:
                    set_only_additional_answer = True
                    variable = self.hardcoded_other_answers[variable]

                # Find the corresponding question
                child_query = select(ChildQuestion).where(
                    ChildQuestion.id == self.hardcoded_id_map[variable]
                )
                user_query = select(UserQuestion).where(
                    UserQuestion.id == self.hardcoded_id_map[variable]
                )

                logger.debug(
                    f"Lookuped question with this ID: {variable} & ID: {self.hardcoded_id_map[variable]}"
                )

                question = self.data_manager.session.exec(
                    child_query
                    if variable in self.relevant_child_variables
                    else user_query
                ).first()

                logger.debug("Question result was then:")
                logger.debug(question)

                if not question or question.id is None:
                    logger.warning(
                        f"Discarding question answer without found saved question: "
                        f"{variable}, {label_row['Variable Label']}"
                    )
                    questions_to_discard.append(variable)
                    continue

                # Handle Multiple Choice
                if (
                    variable_type == "NOMINAL"
                    or variable_type == "ORDINAL"
                    or variable_type == "DICHOTOMOUS"
                ):
                    response_label = labels_df[
                        (labels_df["Variable"] == variable)
                        & (labels_df["Response Code"] == response)
                    ]

                    if not response_label.empty:
                        answer_text = response_label.iloc[0]["Response Label"]

                        # Check if question is for parent or child
                        if self.get_question_filled_in_to_parent(variable):
                            # Create user answer
                            parent_id = self.get_childs_parent_id(child_row.get("CASE"))
                            _, saved_answer = self.create_answer(
                                user_or_child_id=parent_id,
                                question_id=question.id,
                                answer_text=answer_text,
                                set_only_additional_answer=set_only_additional_answer,
                                is_child_question=False,
                            )
                        else:
                            # Create child answer
                            _, saved_answer = self.create_answer(
                                user_or_child_id=db_child_id,
                                question_id=question.id,
                                answer_text=answer_text,
                                set_only_additional_answer=set_only_additional_answer,
                                is_child_question=True,
                            )

                        total_answers += 1
                        self.data_manager.session.add(saved_answer)

                # Handle Text
                elif variable_type == "TEXT":
                    # Check if this is an 'Andere' option for a previous question
                    if " [01]" in variable_label and "Andere" in variable_label:
                        logger.debug(
                            f"Free text Andere triggered! {variable}, {variable_label}"
                        )
                        set_only_additional_answer = True

                    response = child_row.get(preserved_freetext_lookup_key)
                    answer_text = str(response)

                    # Skip if 'nan' or None for additional answers
                    if set_only_additional_answer and (
                        answer_text == "nan" or answer_text is None
                    ):
                        logger.debug("Skipping save due to 'nan' additional answer")
                        continue

                    # Check if question is for parent or child
                    if self.get_question_filled_in_to_parent(variable):
                        # Create user answer
                        parent_id = self.get_childs_parent_id(child_row.get("CASE"))
                        _, saved_answer = self.create_answer(
                            user_or_child_id=parent_id,
                            question_id=question.id,
                            answer_text=answer_text,
                            set_only_additional_answer=set_only_additional_answer,
                            is_child_question=False,
                        )
                    else:
                        # Create child answer
                        _, saved_answer = self.create_answer(
                            user_or_child_id=db_child_id,
                            question_id=question.id,
                            answer_text=answer_text,
                            set_only_additional_answer=set_only_additional_answer,
                            is_child_question=True,
                        )

                    total_answers += 1
                    self.data_manager.session.add(saved_answer)

                else:
                    logger.warning(
                        f"Variable type has no clear processing method: {variable_type}, {variable_label}"
                    )
                    missing += 1

        logger.info(f"Total answers saved: {total_answers}")
        logger.info(f"Missing answers: {missing}")

        self.data_manager.session.flush()

    async def import_additional_data(self) -> int:  # Modified return type
        """Import additional data.

        Returns:
            int: Number of children successfully imported
        """
        logger.info("Importing additional data")

        if not self.data_manager.import_paths.additional_data_path:
            logger.warning("No additional data path provided")
            return 0

        additional_data_df = self.data_manager.load_additional_data_df()

        # First import children with milestone data
        children_imported = await self.import_children_with_milestone_data(
            additional_data_df
        )

        # Then import answers
        self.import_answers(additional_data_df)

        print("Committing changes to databases")
        self.data_manager.session.commit()
        await self.data_manager.user_session.commit()

        logger.info("Additional data imported successfully")
        return children_imported

    async def run_additional_data_import(self) -> int:  # Modified return type
        """Run import of additional data with DB rollback for any errors.

        Returns:
            int: Number of children successfully imported
        """
        logger.info("Starting additional data import")

        try:
            # Import additional data
            children_imported = await self.import_additional_data()

            logger.info(
                f"Additional data import completed successfully. {children_imported} children imported."
            )
            return children_imported

        except Exception as e:
            logger.error(f"Error during additional data import: {e}")
            self.data_manager.session.rollback()
            await self.data_manager.user_session.rollback()
            raise
