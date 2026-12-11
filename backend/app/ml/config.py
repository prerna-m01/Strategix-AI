"""ML pipeline constants for the Campaign Revenue baseline.

See backend/app/ml/README.md for the full use-case writeup (problem
type, target, features, limitations).
"""

# The smallest number of rows for which a train/test split and a
# baseline model are even mechanically meaningful (roughly enough for
# a non-trivial test set at TEST_SIZE below). This is NOT a claim that
# 30 rows produces a production-credible model — it is only the floor
# below which attempting a split is pointless. See
# RECOMMENDED_PRODUCTION_ROWS for what an actually credible baseline
# would need.
MIN_TRAINING_ROWS = 30

# A realistic floor for a baseline that could reasonably inform a
# business decision: enough campaigns, spread across enough distinct
# campaign_type/project_type/industry combinations, that the model
# isn't just memorizing a handful of points.
RECOMMENDED_PRODUCTION_ROWS = 200

TEST_SIZE = 0.2
RANDOM_STATE = 42

TARGET_COLUMN = "revenue_generated"

FEATURE_COLUMNS = [
    "budget",
    "campaign_type",
    "project_type",
    "client_industry",
]

CATEGORICAL_FEATURE_COLUMNS = [
    "campaign_type",
    "project_type",
    "client_industry",
]

# Only campaigns whose revenue is final are learned from. Planned,
# running and paused campaigns have not earned their full revenue yet,
# so training on them would teach the model that campaigns earn less
# than they do.
TRAINING_STATUSES = ("completed",)

# Columns that exist on the raw extracted dataset but must never be
# used as model features: identifiers (no predictive meaning, and
# company_name in particular is not even unique - see the duplicate
# "Publicis Groupe" rows), and columns that are mathematically derived
# from the target (net_return = revenue_generated - budget,
# roi_percent = net_return / budget) which would leak the answer.
# `status` is also excluded: it reflects campaign lifecycle stage
# (e.g. "planned" campaigns have not run yet), which is entangled with
# whether revenue has been realized at all.
EXCLUDED_COLUMNS = [
    "campaign_id",
    "campaign_code",
    "campaign_name",
    "project_id",
    "project_name",
    "company_id",
    "company_name",
    # The agency's own industry is the same for every campaign it runs,
    # so it carries no signal; the client's industry is used instead.
    "company_industry",
    "status",
    "net_return",
    "roi_percent",
]
