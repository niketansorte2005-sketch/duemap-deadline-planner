"""Reproduce the example dashboard without touching the user's task database."""
import argparse
import sys
from pathlib import Path
import tempfile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from duemap.model import instant
from duemap.store import Store
from duemap.planner import work_plan
from duemap.report import write_report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",default="output/demo")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        store=Store(Path(temp)/"synthetic.sqlite3")
        print("Import:",store.import_csv(ROOT/"examples/tasks.csv"))
        plan=work_plan(store.list(),instant("2027-02-01T17:30:00+05:30"),
                       minutes=90,skip_weekends=True)
        print(write_report(plan,args.out))
    print(f"Open {args.out}/plan.html")

if __name__=="__main__":
    main()
