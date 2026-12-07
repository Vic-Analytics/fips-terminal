"""THE factor config: the one place where every factor is described.

The input panel, the ranking table, the comparison, the charts and the "How this
works" page all read from FACTORS below, so a label, unit, direction, source or
date can never disagree between two pages. To change a factor, change it here.

Fields of each factor
  key          short id used in code and in the share link (?rent=30)
  column       column in data/counties.csv that holds the county's value
  label        name shown on screen (uppercase, terminal style)
  description  one plain-language sentence for the input panel
  tooltip      longer hover text: what is measured and why it matters
  unit         unit shown next to every value
  fmt          how one value is printed (Python format string)
  tfmt         the same, for the ranking table (printf style, used by st.dataframe)
  short_unit   unit for narrow table headers
  direction    "higher" = more is better, "lower" = less is better,
               "closer" = nearer to the visitor's preference is better
  source       who publishes the data (named on the methodology page)
  date         the period the data covers
  asof         short source + date for the status bar
  url          where to download it
"""

FACTORS = [
    {
        "key": "rent",
        "column": "rent_2026_09",
        "label": "RENT",
        "description": "Typical monthly rent for a home in the county.",
        "tooltip": "Zillow Observed Rent Index: the typical asking rent across all home types, "
                   "September 2026. Lower is better, so this factor is inverted.",
        "unit": "$/month",
        "fmt": "${:,.0f}/mo",
        "tfmt": "$%,d/mo",
        "short_unit": "$/MO",
        "direction": "lower",
        "source": "Zillow Observed Rent Index (ZORI), county level",
        "date": "September 2026",
        "asof": "ZILLOW SEP 2026",
        "url": "https://www.zillow.com/research/data/",
    },
    {
        "key": "jobmkt",
        "column": "unemp_rate_2023",
        "label": "JOB MARKET",
        "description": "Unemployment rate: the share of people looking for work who have no job.",
        "tooltip": "Unemployed residents as a percent of the civilian labor force, 2023 annual "
                   "average. Lower is better, so this factor is inverted.",
        "unit": "%",
        "fmt": "{:.1f}%",
        "tfmt": "%.1f%%",
        "short_unit": "%",
        "direction": "lower",
        "source": "USDA Economic Research Service, county unemployment data (from BLS LAUS)",
        "date": "2023 annual average",
        "asof": "USDA 2023",
        "url": "https://www.ers.usda.gov/data-products/county-level-data-sets/",
    },
    {
        "key": "jobgrowth",
        "column": "job_growth_pct",
        "label": "JOB GROWTH",
        "description": "How much the number of employed residents grew over five years.",
        "tooltip": "Percent change in employed residents from 2018 to 2023 (annual averages). "
                   "Higher is better.",
        "unit": "% change, 2018-2023",
        "fmt": "{:+.1f}%",
        "tfmt": "%+.1f%%",
        "short_unit": "% CHG 18-23",
        "direction": "higher",
        "source": "USDA Economic Research Service, county employment data (from BLS LAUS)",
        "date": "2018 and 2023 annual averages",
        "asof": "USDA 2018-23",
        "url": "https://www.ers.usda.gov/data-products/county-level-data-sets/",
    },
    {
        "key": "momentum",
        "column": "dom_mig_per_1k",
        "label": "MOMENTUM",
        "description": "Are Americans moving in or out? Net movers from other US counties.",
        "tooltip": "Net domestic migration (people moving in from other US counties minus people "
                   "moving out) per 1,000 residents, July 2023 to June 2024. Higher is better.",
        "unit": "net movers per 1,000 residents",
        "fmt": "{:+.1f} per 1k",
        "tfmt": "%+.1f /1k",
        "short_unit": "PER 1K",
        "direction": "higher",
        "source": "U.S. Census Bureau, county population estimates, Vintage 2024",
        "date": "July 2023 - June 2024",
        "asof": "CENSUS V2024",
        "url": "https://www.census.gov/programs-surveys/popest.html",
    },
    {
        "key": "disaster",
        "column": "fema_disasters",
        "label": "DISASTER RISK",
        "description": "How often the county was in a federal disaster declaration.",
        "tooltip": "Number of distinct FEMA disaster declarations that named the county, "
                   "January 2015 to October 2026, COVID-19 excluded. Lower is better, so this "
                   "factor is inverted.",
        "unit": "declarations, 2015-2026",
        "fmt": "{:.0f} declared",
        "tfmt": "%d",
        "short_unit": "COUNT",
        "direction": "lower",
        "source": "FEMA OpenFEMA, Disaster Declarations Summaries",
        "date": "January 2015 - October 2026",
        "asof": "FEMA OCT 2026",
        "url": "https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2",
    },
    {
        "key": "finance",
        "column": "finance_per_10k",
        "label": "FINANCE JOBS",
        "description": "How many banks, insurers and investment firms are based in the county.",
        "tooltip": "Finance and insurance businesses (NAICS sector 52) per 10,000 residents. "
                   "Business counts are from March 2023; residents are the 2024 estimate. "
                   "Higher is better.",
        "unit": "businesses per 10,000 residents",
        "fmt": "{:.1f} per 10k",
        "tfmt": "%.1f /10k",
        "short_unit": "PER 10K",
        "direction": "higher",
        "source": "U.S. Census Bureau, County Business Patterns (NAICS 52)",
        "date": "2023",
        "asof": "CBP 2023",
        "url": "https://www.census.gov/programs-surveys/cbp.html",
    },
    {
        "key": "climate",
        "column": "temp_f_2015_2024",
        "label": "CLIMATE",
        "description": "Average temperature, scored by how close it is to the one you prefer.",
        "tooltip": "Average of the 120 monthly mean temperatures from 2015 to 2024. A county "
                   "scores best when its average is closest to your preferred temperature.",
        "unit": "deg F, 2015-2024 average",
        "fmt": "{:.1f}°F",
        "tfmt": "%.1f°F",
        "short_unit": "°F",
        "direction": "closer",
        "source": "NOAA National Centers for Environmental Information, nClimDiv county data",
        "date": "2015-2024 (file of November 5, 2026)",
        "asof": "NOAA 2015-24",
        "url": "https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/",
    },
]

# The visitor's preferred temperature for the CLIMATE factor (a slider on the input panel).
CLIMATE_PREF = {"default": 60, "min": 40, "max": 80, "step": 1, "unit": "°F"}

# The visitor allocates this many points across the factors.
POINT_BUDGET = 100

# Preset allocations, named after the factors they favor. Each adds up to exactly 100.
# "temp" (optional) also sets the preferred temperature; other presets leave it alone.
PRESETS = {
    "BALANCED": {"note": "Every factor counts about the same (100 does not split evenly by 7).",
                 "points": {"rent": 15, "jobmkt": 15, "jobgrowth": 14, "momentum": 14,
                            "disaster": 14, "finance": 14, "climate": 14}},
    "SAVER": {"note": "Low rent first, then a steady job market.",
              "points": {"rent": 50, "jobmkt": 15, "jobgrowth": 5, "momentum": 5,
                         "disaster": 10, "finance": 10, "climate": 5}},
    "CAREER LAUNCH": {"note": "Finance employers, low unemployment and job growth.",
                      "points": {"rent": 10, "jobmkt": 20, "jobgrowth": 25, "momentum": 10,
                                 "disaster": 0, "finance": 35, "climate": 0}},
    "SUNSEEKER": {"note": "Warm weather (prefers 72°F), fewer disasters, fair rent.",
                  "points": {"rent": 15, "jobmkt": 10, "jobgrowth": 5, "momentum": 5,
                             "disaster": 15, "finance": 5, "climate": 45}, "temp": 72},
    "SAFE HARBOR": {"note": "Fewest federal disaster declarations and a stable job market.",
                    "points": {"rent": 15, "jobmkt": 20, "jobgrowth": 5, "momentum": 0,
                               "disaster": 40, "finance": 10, "climate": 10}},
    "BOOMTOWN": {"note": "Where people and jobs are growing fastest.",
                 "points": {"rent": 10, "jobmkt": 10, "jobgrowth": 35, "momentum": 35,
                            "disaster": 0, "finance": 10, "climate": 0}},
}
DEFAULT_PRESET = "BALANCED"       # what a new visitor sees, and what RESET returns to

# Quick lookups, so code can write BY_KEY["rent"]["label"].
BY_KEY = {f["key"]: f for f in FACTORS}
KEYS = [f["key"] for f in FACTORS]

# Safety check when the app starts: every preset names every factor and adds to the budget.
for _name, _p in PRESETS.items():
    assert set(_p["points"]) == set(KEYS), f"preset {_name} must list every factor"
    assert sum(_p["points"].values()) == POINT_BUDGET, f"preset {_name} must add to {POINT_BUDGET}"


def fmt_value(key, value):
    """Print one county's value for a factor with its unit, or a dash if blank."""
    if value is None or value != value:          # value != value is True only for NaN
        return "—"
    return BY_KEY[key]["fmt"].format(value)
