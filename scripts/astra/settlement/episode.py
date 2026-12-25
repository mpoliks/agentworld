"""Check the transfer and explicit memory chronology against immutable archived data."""

import sys

from scripts.astra.records.history import read


def check(log):
    gifts = [
        (i, e["by"], e["day"], e["what"], e["units"])
        for i, e in enumerate(log)
        if e["kind"] == "give" and {e["by"], e["to"]} == {"Juna", "Yovis"}
    ]
    assert gifts == [
        (56388, "Juna", 39, "fibre", 600),
        (59666, "Yovis", 41, "fibre", 600),
        (62300, "Yovis", 43, "fibre", 600),
    ]
    writes = [
        i
        for i, e in enumerate(log)
        if e["kind"] == "remember" and e["by"] == "Yovis" and 39 <= e["day"] <= 43
    ]
    assert writes == [57272, 58557, 62626]
    assert "still unpaid" in log[58557]["text"] and "Juna DEBT PAID IN FULL" in log[62626]["text"]
    assert len(log[58557]["text"]) == 890
    for i in (59030, 60332, 61642):
        assert log[i]["kind"] == "day" and log[i]["people"]["Yovis"][1::2] == [1, 890]
    assert (
        log[61006]["kind"] == "refused"
        and log[61006]["what"] == "give"
        and "Juna" in log[61006]["why"]
    )
    print("Transfer, memory and refusal chronology verified.")


if __name__ == "__main__":
    check(read(sys.argv[1])["log"])
