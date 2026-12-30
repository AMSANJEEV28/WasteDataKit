# Privacy and operational safety

Use the loopback service on a trusted workstation. Uploaded files are processed on the machine running Streamlit. A remotely hosted server receives your files. Avoid uploading private field data to a public demo. Core functions require no telemetry, account, remote basemap or API key.

Restrict access to originals, temporary directories, YAML and exports. Avoid personal details in free-text notes. Pseudonymous IDs, unusual trips, facility coordinates, map layers and small group summaries can identify people in combination. Do not commit private inputs to a repository.

```python
import pandas as pd
from wastedatakit.privacy import privatize

source = pd.DataFrame({"phone": ["example"], "household_id": ["001"], "latitude": [29.4567]})
reduced = privatize(source, remove=["phone"], identifiers=["household_id"], precision=2)
assert "phone" not in reduced and reduced.latitude.iloc[0] == 29.46
```

The function uses keyed pseudonyms. Each call creates a new random key unless you supply a protected key. Remove exact geometry before rounding coordinates. Check other columns, linked reports and raw exports independently. These actions reduce disclosure risk and cannot guarantee anonymity.

Local archives have expansion and path checks. Do not process arbitrary files in a privileged account. No uploaded Python, pickle, model or macro execution is offered. The application and dependencies have not undergone an independent security assessment.
