"""A bound selected for an illustrative project only."""

import wastedatakit as wdk
from wastedatakit.validation import Rule, RuleResult


class Limit(Rule):
    rule_id = "PROJECT-001"
    required_columns = ["quantity_kg"]

    def evaluate(self, data):
        return RuleResult.from_mask(data.quantity_kg > 5000, "Check the project-specific limit.")


r = wdk.Pipeline().register(Limit()).run("datasets/examples/acceptance.csv")
print(r.explain_rule("PROJECT-001"))
assert r.explain_rule("PROJECT-001")["failed"] == 1
