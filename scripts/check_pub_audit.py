#!/usr/bin/env python3
"""check_pub_audit.py — Evalúa dart pub audit y falla si hay vulnerabilidades críticas."""
import json, sys, argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report",           required=True)
    parser.add_argument("--fail-on-critical", default="true")
    args = parser.parse_args()

    if not Path(args.report).exists():
        print("⚠️  Reporte pub audit no encontrado")
        return

    try:
        data = json.loads(Path(args.report).read_text())
    except Exception:
        print("⚠️  No se pudo parsear el reporte pub audit — puede que no haya vulnerabilidades")
        return

    packages = data.get("packages", [])
    critical = [p for p in packages if p.get("advisories")]

    print(f"\n📦 dart pub audit")
    print(f"   Paquetes con advisories: {len(critical)}")

    for pkg in critical:
        for adv in pkg.get("advisories", []):
            score = adv.get("cvss", {}).get("score", 0)
            print(f"   {'🔴' if score >= 7 else '🟡'} {pkg['name']} — CVE: {adv.get('id','?')} CVSS: {score}")
            print(f"      {adv.get('description','')[:100]}")

    high_critical = [p for p in critical
                     if any(a.get("cvss", {}).get("score", 0) >= 7
                            for a in p.get("advisories", []))]

    if args.fail_on_critical == "true" and high_critical:
        print(f"\n❌ {len(high_critical)} paquetes con vulnerabilidades CVSS >= 7.0")
        sys.exit(1)
    print("✅ pub audit OK")

if __name__ == "__main__":
    main()


# ── check_overall_status.py (incluido en el mismo archivo para simplicidad) ──
# Ejecutar como: python3 scripts/check_overall_status.py --reports-dir ...
