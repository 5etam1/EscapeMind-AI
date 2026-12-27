# Analyze Player Performance
def get_player_memory(state):

    history = state["history"]

    concept_stats = {}

    # تجميع أداء اللاعب لكل Concept
    for item in history:

        concept = item["concept"]

        if concept not in concept_stats:

            concept_stats[concept] = {
                "puzzles": 0,
                "attempts": 0
            }

        concept_stats[concept]["puzzles"] += 1
        concept_stats[concept]["attempts"] += item["attempts"]


    strong_concepts = []
    practice_concepts = []
    weak_concepts = []

    # Classify Concepts
    for concept, stats in concept_stats.items():

        average_attempts = (
            stats["attempts"] / stats["puzzles"]
        )

        if average_attempts == 1:

            strong_concepts.append(concept)

        elif average_attempts < 3:

            practice_concepts.append(concept)

        else:

            weak_concepts.append(concept)


    return {
        "strong_concepts": strong_concepts,
        "practice_concepts": practice_concepts,
        "weak_concepts": weak_concepts,
        "concept_stats": concept_stats
    }