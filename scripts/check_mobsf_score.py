#!/usr/bin/env python3
"""check_mobsf_score.py — Evalúa el reporte MobSF y falla si el score es bajo."""
import json, sys, argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report",           required=True)
    parser.add_argument("--min-score",        type=int, default=60)
    parser.add_argument("--fail-on-critical", default="true")
    args = parser.parse_args()

    if not Path(args.report).exists():
        print("⚠️  Reporte MobSF no encontrado — saltando verificación")
        return

    data = json.loads(Path(args.report).read_text())

    score       = data.get("appsec", {}).get("security_score", 100)
    high_issues = data.get("high", [])
    title       = data.get("app_name", "app")

    print(f"\n📱 MobSF — {title}")
    print(f"   Security Score : {score}/100  (mínimo requerido: {args.min_score})")
    print(f"   HIGH issues    : {len(high_issues)}")

    for issue in high_issues[:10]:
        print(f"   🟠 {issue.get('title','?')} — {issue.get('description','')[:80]}")

    if args.fail_on_critical == "true":
        if score < args.min_score:
            print(f"\n❌ Score {score} por debajo del mínimo {args.min_score}")
            sys.exit(1)
        if len(high_issues) > 0:
            print(f"\n❌ {len(high_issues)} issues HIGH en MobSF")
            sys.exit(1)
    print("✅ MobSF OK")

if __name__ == "__main__":
    main()
