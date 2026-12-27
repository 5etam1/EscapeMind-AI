from pydantic import BaseModel, Field, field_validator, model_validator


def check_choices(choices):
    unique_choices = {choice.strip().casefold() for choice in choices}
    if "" in unique_choices or len(unique_choices) != len(choices):
        raise ValueError("Choices must be non-empty and different")
    return choices

# Common Puzzle Fields
class BasePuzzle(BaseModel):

    question: str
    concept: str
    hint_1: str
    hint_2: str
    explanation: str
    source_chunk_id: int = Field(gt=0)
    evidence: str


##################################
# Room 1 - Multiple Choice

class MCQPuzzle(BasePuzzle):

    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)

    @field_validator("options")
    @classmethod
    def validate_options(cls, options):
        return check_choices(options)


##################################
# Room 2 - Ordering Puzzle

class OrderingPuzzle(BasePuzzle):

    steps: list[str] = Field(min_length=4, max_length=4)
    correct_order: list[int] = Field(min_length=4, max_length=4)

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, steps):
        return check_choices(steps)

    # التحقق من صحة ترتيب الأرقام
    @model_validator(mode="after")
    def validate_order(self):

        if sorted(self.correct_order) != [0, 1, 2, 3]:
            raise ValueError("Invalid step order")

        return self


##################################
# Room 3 - Scenario Puzzle

class ScenarioPuzzle(MCQPuzzle):

    scenario: str


##################################
# Room Schemas

class Room1(BaseModel):

    room_intro: str
    puzzles: list[MCQPuzzle] = Field(min_length=3, max_length=3)


class Room2(BaseModel):

    room_intro: str
    puzzles: list[OrderingPuzzle] = Field(min_length=3, max_length=3)


class Room3(BaseModel):

    room_intro: str
    puzzles: list[ScenarioPuzzle] = Field(min_length=3, max_length=3)
