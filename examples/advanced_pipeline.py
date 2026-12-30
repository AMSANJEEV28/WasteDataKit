"""Pipeline composition and review using declared date and quantity conventions."""

from wastedatakit import Pipeline

p = (
    Pipeline(random_state=42)
    .standardize_columns()
    .normalize_text(title_case=True)
    .standardize_categories(aliases={"Plstic": "Plastic"})
    .convert_units(target="kg")
    .validate_dates(dayfirst=True)
    .detect_duplicates(mode="semantic", action="flag")
    .handle_missing(strategy="flag")
    .detect_outliers(method="threshold", maximum=5000)
    .validate_domain_rules()
    .calculate_quality()
)
r = p.run("datasets/examples/acceptance.csv")
print(r.summary())
assert r.cleaned_data.waste_category_standardized.iloc[5] == "Plastic"
assert len(r.restore()) == 10
