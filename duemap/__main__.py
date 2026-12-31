"""CLI for a local deadline database. No network access or account required."""
import argparse
import json
import sqlite3
from datetime import datetime,timezone
from .model import Task, instant, zone
from .store import Store
from .planner import work_plan
from .report import write_report

def task_args(p, include_id=True):
    if include_id: p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--kind", choices=["timed","date","unknown"],required=True)
    p.add_argument("--due",default="")
    p.add_argument("--zone",default="")
    p.add_argument("--minutes",required=True,type=int)
    p.add_argument("--priority",default=2,type=int)

def main(argv=None):
    p=argparse.ArgumentParser(prog="duemap",description=__doc__)
    p.add_argument("--db",default="duemap.sqlite3")
    sub=p.add_subparsers(dest="command",required=True)
    imp=sub.add_parser("import",help="Import a CSV without overwriting tasks");imp.add_argument("csv")
    add=sub.add_parser("add");task_args(add)
    edit=sub.add_parser("edit",help="Replace task details; done state is preserved");task_args(edit)
    for name in ("done","reopen"):
        sub.add_parser(name).add_argument("id")
    listing=sub.add_parser("list");listing.add_argument("--tz",default="Asia/Kolkata");listing.add_argument("--now")
    plan=sub.add_parser("plan");plan.add_argument("--tz",default="Asia/Kolkata");plan.add_argument("--now")
    plan.add_argument("--days",type=int,default=7);plan.add_argument("--start",default="18:00")
    plan.add_argument("--daily-minutes",type=int,default=120);plan.add_argument("--skip-weekends",action="store_true")
    plan.add_argument("--out",default="output")
    args=p.parse_args(argv)
    store=Store(args.db)
    try:
        if args.command=="import":
            added,unchanged=store.import_csv(args.csv)
            print(f"Imported {added}; unchanged {unchanged}")
        elif args.command in ("add","edit"):
            fields={k:getattr(args,k) for k in ("id","title","category","kind","due","zone","minutes","priority")}
            task=Task.parse(fields)
            if args.command=="add": store.add(task)
            else: store.update(task.id,**{k:v for k,v in task.fields().items() if k!="id"})
            print(f"Saved {task.id}")
        elif args.command in ("done","reopen"):
            store.update(args.id,done=args.command=="done")
            print(f"{args.id}: {args.command}")
        elif args.command=="list":
            now=instant(args.now) if args.now else datetime.now(timezone.utc)
            tz=zone(args.tz)
            for task in store.list():
                print(f"{task.id:14} {task.state(now):12} {task.minutes:4} min  {task.title} — {task.due_label(tz)}")
        elif args.command=="plan":
            now=instant(args.now) if args.now else datetime.now(timezone.utc)
            result=work_plan(store.list(),now,args.tz,args.days,args.start,args.daily_minutes,args.skip_weekends)
            stats=write_report(result,args.out)
            print(json.dumps(stats,indent=2))
            print(f"Open {args.out}/plan.html")
    except (ValueError,OSError,sqlite3.Error,OverflowError) as exc:
        p.exit(1,f"duemap: {exc}\n")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
