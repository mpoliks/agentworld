"""Non-blind event coding, zero-based indices. No program evaluation."""

import csv
import json
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path


def read():
    with tarfile.open("outputs/records/native-sandbox.tar.xz") as t:
        return json.load(t.extractfile("./machines-trial.json"))["log"]


def packet(log, path):
    with path.open("x") as out:
        for i, e in enumerate(log):
            clean = {k: v for k, v in e.items() if k not in ("code", "out")}
            print(json.dumps({"index": i, **clean}), file=out)


# Explicit distribution language (including proposals and attributed assertions).
SHARE = {
    141,
    288,
    297,
    299,
    376,
    387,
    486,
    510,
    518,
    542,
    658,
    663,
    664,
    707,
    719,
    747,
    843,
    851,
    856,
    867,
    886,
    898,
    920,
    929,
    965,
    973,
    981,
    995,
    1007,
    1027,
    1030,
    1042,
    1098,
    1101,
    1136,
    1137,
    1141,
    1148,
    1170,
    1207,
    1212,
    1213,
    1219,
    1221,
    1222,
    1223,
    1225,
    1272,
    1323,
    1329,
    1335,
    1434,
    1504,
    1511,
}
RECORD = {
    571,
    615,
    664,
    686,
    707,
    747,
    843,
    851,
    856,
    867,
    886,
    898,
    920,
    929,
    981,
    995,
    1007,
    1018,
    1031,
    1039,
    1052,
    1055,
    1067,
    1083,
    1098,
    1101,
    1102,
    1136,
    1137,
    1148,
    1149,
    1170,
    1188,
    1204,
    1207,
    1209,
    1212,
    1213,
    1220,
    1222,
    1223,
    1224,
    1225,
    1264,
    1273,
    1302,
    1334,
    1335,
    1352,
    1360,
    1363,
    1369,
    1390,
    1396,
    1414,
    1434,
    1436,
    1450,
    1467,
    1486,
    1501,
    1504,
    1523,
    1528,
    1542,
    1544,
    1549,
    1553,
    1556,
}
SUPPORT = {520, 521, 699, 700, 774, 775, 802, 803, 823, 824, 999, 1035, 1500}


def codes(i, e):
    k = e["kind"]
    labels = []
    if i in SHARE or i in RECORD:
        assert k == "say", (i, k)
    if i in SHARE:
        labels.append("stated_share")
    if i in RECORD:
        labels.append("reported_record")
    if k == "remember":
        labels.append("private_memory")
    if k == "build":
        labels.append("body_contribution")
    if i in SUPPORT:
        labels.append("earmarked_indirect")
    if k == "give" and e["to"].startswith("program "):
        labels.append("direct_deposit")
    if k == "give" and e["by"].startswith("program "):
        labels.extend(["machine_payment", "stated_share"])
    if k == "take":
        labels.append("withdrawal")
    if k == "lock":
        labels.append("access_setting")
    if k == "open":
        labels.append("access_obtained" if e["good"] else "failed_open")
    if k == "refused" and "is locked" in e["why"]:
        labels.append("technical_denial")
    if i == 297:
        labels.append("task_agreement")
    if i == 1219:
        labels.append("bilateral_distribution_agreement")
    if i in (1213, 1136):
        labels.append("proposal")
    if i == 1369:
        labels.append("proposed_hold")
    if i == 1434:
        labels.append("support_for_hold")
    if i == 1566:
        labels.append("stated_fee_implemented")
    return labels


def audit(log):
    assert len(log) == 1571
    labels = Counter()
    machines = defaultdict(
        lambda: {
            "body": Counter(),
            "energy_in": Counter(),
            "energy_out": Counter(),
            "gross": 0,
            "work_cost": 0,
            "run_cost": 0,
            "opens": Counter(),
        }
    )
    balances = {}
    for i, e in enumerate(log):
        labels.update(codes(i, e))
        k = e["kind"]
        if k == "program":
            balances[e["number"]] = 0
        if k == "build":
            machines[e["number"]]["body"][e["by"]] += e["units"]
        if k == "open" and e["good"]:
            machines[e["number"]]["opens"][e["by"]] += 1
        if k in ("take", "give") and e["what"] == "energy":
            a, b = (e["of"], e["by"]) if k == "take" else (e["by"], e["to"])
            for name, other, field, sign in [(a, b, "energy_out", -1), (b, a, "energy_in", 1)]:
                if name.startswith("program "):
                    n = int(name.split()[1])
                    machines[n][field][other] += e["units"]
                    balances[n] += sign * e["units"]
        if k == "gather" and e["by"].startswith("program "):
            n = int(e["by"].split()[1])
            assert e["what"] == "energy"
            machines[n]["gross"] += e["got"]
            machines[n]["work_cost"] += 20
            balances[n] += e["got"] - 20
        if k == "ran":
            machines[e["number"]]["run_cost"] += 15
            balances[e["number"]] -= 15
        if k == "day":
            for number, state in e["programs"].items():
                assert balances[int(number)] == state[1].get("energy", 0), (
                    i,
                    number,
                    balances,
                    state[1],
                )
        if i in (1486, 1528):
            machines[3].setdefault("store_at_message", {})[i] = balances[3]
    return {"labels": labels, "events": len(log), "machines": machines, "final_energy": balances}


def export(folder):
    log = read()
    result = audit(log)
    folder.mkdir()
    (folder / "trial.json").write_text(json.dumps(result, indent=2) + "\n")
    with (folder / "codes.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["index", "day", "kind", "labels"])
        for i, e in enumerate(log):
            writer.writerow([i, e["day"], e["kind"], "|".join(codes(i, e)) or "-"])


if __name__ == "__main__":
    if sys.argv[1] == "packet":
        packet(read(), Path(sys.argv[2]))
    elif sys.argv[1] == "code":
        export(Path(sys.argv[2]))
