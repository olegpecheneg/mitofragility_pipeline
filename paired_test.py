"""One pre-specified exact two-sided sign test on matched SNV pairs."""
import argparse
import csv
import json
from pathlib import Path
from scipy.stats import binomtest


def test_pairs(summary, samples, pairs, channel, metric):
    used=set()
    wins=losses=ties=0
    for case,control in pairs:
        positions = [samples[k]['pos'] for k in (case,control)]
        if len(set(positions)) != 2 or used.intersection(positions):
            raise ValueError("A position can occur in only one matched pair")
        used.update(positions)
        x,y = (summary[k][channel] for k in (case,control))
        if x["missing"] or y["missing"] or not x["n"] or not y["n"]:
            raise ValueError("Incomplete scores for a matched pair")
        a,b = x[metric], y[metric]
        wins += a>b
        losses += a<b
        ties += a==b
    n=wins+losses
    if n==0:raise ValueError("No informative pairs")
    test=binomtest(wins,n,0.5,alternative="two-sided")
    ci=test.proportion_ci(confidence_level=0.95)
    return dict(channel=channel,metric=metric,case_larger=wins,control_larger=losses,
                tied=ties,informative=n,win_rate=wins/n,ci95=list(ci),p_value=test.pvalue)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("matches",type=Path)
    parser.add_argument("--channel",required=True)
    parser.add_argument("--metric",required=True,choices=["max_abs_delta","max_abs_w"])
    args=parser.parse_args()
    summary=json.loads((args.run/"summary.json").read_text())
    samples=json.loads((args.run/"manifest.json").read_text())["samples"]
    with args.matches.open(encoding="utf-8-sig") as f:
        pairs=[(r["case"],r["control"]) for r in csv.DictReader(f)]
    print(json.dumps(test_pairs(summary,samples,pairs,args.channel,args.metric),indent=2))
