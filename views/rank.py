"""F1 RANK: the 100-point input panel (part 1), the top-5 analysis, then the full ranking table (part 2)."""
from lib import ui
from lib.inputs import input_panel
from lib.motion import analysis_panel
from lib.ranking import ranking_panel
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = input_panel()
table, _, _ = score_counties(scored, points, temp)
analysis_panel(table, scored, excluded, df, temp)
ranking_panel(scored, excluded, points, temp, table)
