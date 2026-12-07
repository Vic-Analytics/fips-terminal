"""F2 COMPARE: two counties side by side under the visitor's current weights (part 3)."""
from lib import state, ui
from lib.compare import compare_panel
from lib.scoring import score_counties

df, scored, excluded, blank_counts = ui.get_data()
points, temp, weights, used_equal = state.current()
table, _, _ = score_counties(scored, points, temp)
compare_panel(df, table, excluded, weights, temp)
