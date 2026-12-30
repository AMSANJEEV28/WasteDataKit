import pandas as pd

import wastedatakit as w


def test_source(tmp_path):
    x = w.load("datasets/examples/acceptance.csv")
    assert w.profile(x)["rows"] == 10
    r = w.clean(x)
    assert x.iloc[0, 0] == "001"
    p = r.export_csv(tmp_path / "data.csv")
    assert w.load(p).record_id.iloc[0] == "001"
    pd.testing.assert_frame_equal(r.restore(), x)
