"""Stable command-line access to explicit semantic packets and benchmark scores."""
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .identity import canonical, ContractError
from .provenance import read
from .packet import read_packet
from .rulepack import evaluate_scoped_packet
from .benchmark import score, compare

def parser():
    p=argparse.ArgumentParser(prog="principia",description="Evidence-bounded principle reasoning")
    p.add_argument("--version",action="version",version=__version__)
    commands=p.add_subparsers(dest="command",required=True)
    audit=commands.add_parser("audit",help="Evaluate a structured packet and explicitly selected rule pack")
    for name,help_text in [("packet","Versioned semantic packet JSON"),("rules","Versioned trusted rule pack JSON"),
                           ("context","Explicit scope context JSON"),("root","Local source root")]:
        audit.add_argument("--"+name,required=True,type=Path,help=help_text)
    sc=commands.add_parser("score",help="Score sealed predictions against pinned truth labels")
    for n in ("manifest","labels","predictions"):
        sc.add_argument("--"+n,required=True,type=Path)
    comp=commands.add_parser("compare",help="Compare two sealed prediction receipts")
    for n in ("manifest","labels","baseline","candidate"):
        comp.add_argument("--"+n,required=True,type=Path)
    for cmd in (audit,sc,comp):
        cmd.add_argument("--out",type=Path,help="New report file; default stdout; never overwrite")
    return p

def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=="audit":
            packet=read_packet(args.packet.read_bytes())
            result=evaluate_scoped_packet(packet,read(args.rules),read(args.context),args.root)
        elif args.command=="score":
            result=score(read(args.manifest),read(args.labels),read(args.predictions))
        else:
            result=compare(read(args.manifest),read(args.labels),read(args.baseline),read(args.candidate))
        data=canonical(result)+"\n"
        if args.out:
            with args.out.open("x",encoding="utf-8") as f:
                f.write(data)
        else:
            sys.stdout.write(data)
        return 0
    except (ContractError,OSError,ValueError,KeyError,TypeError) as exc:
        print("principia: "+str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
