import pandas as pd
import pytest

from src.data import product_blocks, profile, read_table
from src.explore import summarize, unmatched


def test_sales_and_basket_grain():
    t = pd.DataFrame(dict(product_id=[1, 2, 1], sales_value=[2., 3., 2.],
                          household_key=[1]*3, basket_id=[7, 7, 8], week_no=[1, 1, 2]))
    p = pd.DataFrame(dict(product_id=[1], department=["Food"]))
    weekly, dept, visits = summarize(t, p)
    assert weekly.tolist() == [5, 2]
    assert dept.sum() == 7 and dept["Food"] == 4
    assert visits[1] == 2
    assert unmatched(t, pd.concat([p, p]), ["product_id"]) == 1
    with pytest.raises(pd.errors.MergeError):
        summarize(t, pd.concat([p, p]))


def test_cross_chunk_duplicates():
    rows = pd.DataFrame(dict(product_id=[1, 2, 2, 2], store_id=[4]*4,
                             week_no=[1]*4, display=["A", "B", "B", "C"]))
    audits = [profile("causal_data", b) for b in product_blocks([rows[:2], rows[2:]])]
    assert sum(a["repeats"] for a in audits) == 1
    assert sum(a["repeated_keys"] for a in audits) == 2
    with pytest.raises(ValueError):
        list(product_blocks([rows[::-1]]))


def test_input_codes_and_blanks(tmp_path):
    (tmp_path / "sample.csv").write_text("DISPLAY,VALUE\n01, \nA,NA\n")
    frame = read_table("sample", tmp_path)
    assert frame.display.tolist() == ["01", "A"]
    assert pd.isna(frame.value[0])
    assert frame.value[1] == "NA"
