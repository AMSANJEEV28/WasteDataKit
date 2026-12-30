# Machine learning anomaly detection

Install the ML extra. `examples/anomaly_detection.py` exercises all three learning methods on the same material groups. `anomaly.features` adds numerical fields. The named target field enters first. Missing inputs remove a row from assessment, with a reason in the output. Authorise any upstream estimation separately.

**Isolation Forest** uses seeded random splits. The reported score reverses the decision function, with a positive value indicating a review candidate. The default is 100 estimators and automatic contamination.

**Local Outlier Factor** compares local neighbourhood density. For in-sample screening the table includes the negated outlier factor and fitted cutoff. The separate `Detector("lof")` uses novelty mode and must score unseen rows only. The group must be larger than the neighbour count.

**DBSCAN** marks noise under the selected distance metric, radius and minimum support. A small isolated cluster can contain valid observations. Groups over 20,000 are skipped for memory safety. Distance-based methods standardise inputs by default.

The batch screen is descriptive. For held-out predictions use `Detector.fit` and `Detector.score` with the same feature order. Never use detector output as a probability of error. Check drift and maintain a record of events that are unusual but valid.
