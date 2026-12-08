"""The optional input quiz: seven trade-off questions that fill in the 100 points for you.

How the answers become points
  1. Every factor starts with 1 "vote", so no factor drops out just because a question did not
     ask about it.
  2. Each answer adds votes to the factor(s) it favors (the "votes" of each option below).
  3. Each factor's share of all votes x 100 gives its points. The points are rounded to steps
     of 5, like the boxes, with the largest-remainder rule so they always add to exactly 100.
  4. The temperature question sets the preferred temperature for CLIMATE.
After the quiz the visitor sees the result in the normal panel and can still edit every box.
The weights are then worked out from the points exactly as for any other answers
(lib/scoring.py), so the quiz never changes how the fit score is calculated.
"""
from lib.factors import KEYS, POINT_BUDGET

STEP = 5           # points are rounded to steps of 5, like the + / - buttons on the boxes
BASE_VOTES = 1     # every factor starts with this many votes

# Each question: an id, the question, and its options. Each option has the words shown on
# screen and either "votes" (factor key: extra votes) or "temp" (preferred temperature, °F).
QUESTIONS = [
    {"id": "q_rent_finance",
     "text": "Would you pay about $400/month more rent to live where there are many more "
             "banks, insurers and investment firms?",
     "options": [
         {"label": "No. I would rather keep my rent low.", "votes": {"rent": 3}},
         {"label": "Maybe, if the difference is big.", "votes": {"rent": 1, "finance": 1}},
         {"label": "Yes. The career comes first.", "votes": {"finance": 3}},
     ]},
    {"id": "q_jobs_weather",
     "text": "Would you rather live where jobs are easy to find but you dislike the weather, "
             "or where the weather is right but the job hunt is harder?",
     "options": [
         {"label": "Easy job hunt, whatever the weather.", "votes": {"jobmkt": 3}},
         {"label": "Somewhere in between.", "votes": {"jobmkt": 1, "climate": 1}},
         {"label": "The right weather, even with a harder job hunt.", "votes": {"climate": 3}},
     ]},
    {"id": "q_growth_disaster",
     "text": "Would you pick a county where jobs are growing fast but federal disasters "
             "(storms, floods, fires) are declared often, or a slower one where they are rare?",
     "options": [
         {"label": "Fast job growth. I can live with the risk.", "votes": {"jobgrowth": 3}},
         {"label": "Both matter about the same.", "votes": {"jobgrowth": 1, "disaster": 1}},
         {"label": "Rare disasters. Safety comes first.", "votes": {"disaster": 3}},
     ]},
    {"id": "q_momentum_rent",
     "text": "Places people are moving to tend to get pricier. Would you pay more rent to be "
             "where people are moving in?",
     "options": [
         {"label": "Yes. I want to be where people are heading.", "votes": {"momentum": 3}},
         {"label": "A little more, not a lot.", "votes": {"momentum": 1, "rent": 1}},
         {"label": "No. I'll take the cheaper, quieter place.", "votes": {"rent": 3}},
     ]},
    {"id": "q_finance_any",
     "text": "Is a job in finance the plan, or would any good job do?",
     "options": [
         {"label": "Finance. That is the plan.", "votes": {"finance": 3}},
         {"label": "Finance ideally, but I'm flexible.", "votes": {"finance": 1, "jobmkt": 1}},
         {"label": "Any good job will do.", "votes": {"jobmkt": 2, "jobgrowth": 1}},
     ]},
    {"id": "q_weather_matters",
     "text": "How much does the weather matter to you when you pick a place to live?",
     "options": [
         {"label": "A lot.", "votes": {"climate": 3}},
         {"label": "Some.", "votes": {"climate": 1}},
         {"label": "Hardly at all.", "votes": {}},
     ]},
    {"id": "q_temp",
     "text": "Which yearly average temperature sounds best? (Cities are their county's "
             "2015-2024 average from the CLIMATE data.)",
     "options": [
         {"label": "Cool, about 51°F (Chicago, Denver, Boston)", "temp": 51},
         {"label": "Mild, about 57°F (New York City, Philadelphia)", "temp": 57},
         {"label": "Warm, about 63°F (Atlanta, Los Angeles)", "temp": 63},
         {"label": "Hot, about 68°F (Dallas, Austin)", "temp": 68},
         {"label": "Very hot, about 74°F (Phoenix, Tampa)", "temp": 74},
     ]},
]


def votes(answers):
    """Total votes per factor. `answers` maps question id -> index of the chosen option."""
    total = {k: BASE_VOTES for k in KEYS}
    for q in QUESTIONS:
        i = answers.get(q["id"])
        if i is None:
            continue
        for k, v in q["options"][i].get("votes", {}).items():
            total[k] += v
    return total


def to_points(vote_totals):
    """Votes -> whole points in steps of STEP that add to exactly POINT_BUDGET.

    Largest-remainder rule: give each factor the whole steps it has earned, then hand the
    steps still left over to the factors with the biggest leftover fractions (ties go to the
    factor listed first)."""
    steps = POINT_BUDGET // STEP                                   # 100 / 5 = 20 steps
    all_votes = sum(vote_totals.values())
    exact = {k: vote_totals[k] / all_votes * steps for k in KEYS}  # steps earned, with fractions
    given = {k: int(exact[k]) for k in KEYS}                       # whole steps first
    left = steps - sum(given.values())
    by_fraction = sorted(KEYS, key=lambda k: exact[k] - given[k], reverse=True)  # stable sort
    for k in by_fraction[:left]:
        given[k] += 1
    return {k: given[k] * STEP for k in KEYS}


def result(answers):
    """(points, temp) for a full set of answers; temp is None if the question was skipped."""
    points = to_points(votes(answers))
    temp = None
    for q in QUESTIONS:
        i = answers.get(q["id"])
        if i is not None and "temp" in q["options"][i]:
            temp = q["options"][i]["temp"]
    return points, temp


def all_answered(answers):
    return all(answers.get(q["id"]) is not None for q in QUESTIONS)


# Safety check when the app starts: every vote names a real factor.
for _q in QUESTIONS:
    for _o in _q["options"]:
        assert set(_o.get("votes", {})) <= set(KEYS), f"{_q['id']} names an unknown factor"
