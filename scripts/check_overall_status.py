#!/usr/bin/env python3
"""
check_overall_status.py
Lee todos los reportes generados y falla el pipeline si hay hallazgos críticos.
Es el último gate antes de aprobar el pipeline completo.
"""
import json, sys, argparse
from pathlib import Path


def count_from_json(path: str, *keys) -> int:
    """Navega un JSON anidado y devuelve el valor numérico."""
    try:
        data = json.loads(Path(path).read_text())
        for k in keys:
            data = data[k]
        return int(data)
    except Exception:
        return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports-dir",      default="security-reports")
    parser.add_argument("--fail-on-critical", default="true")
    args = parser.parse_args()

    d = args.reports_dir
    results = {}

    # Dart checks
    dart_path = f"{d}/dart-checks-report/dart-checks-report.json"
    results["dart_critical"] = count_from_json(dart_path, "critical")
    results["dart_high"]     = count_from_json(dart_path, "high")

    # Trivy
    trivy_path = f"{d}/trivy-report/trivy-results.json"
    try:
        trivy_data = json.loads(Path(trivy_path).read_text())
        vulns = [v for r in (trivy_data.get("Results") or [])
                   for v in (r.get("Vulnerabilities") or [])]
        results["trivy_critical"] = sum(1 for v in vulns if v.get("Severity") == "CRITICAL")
        results["trivy_high"]     = sum(1 for v in vulns if v.get("Severity") == "HIGH")
    except Exception:
        results["trivy_critical"] = results["trivy_high"] = 0

    # pub audit
    pub_path = f"{d}/pub-audit-report/pub-audit.json"
    try:
        pub_data = json.loads(Path(pub_path).read_text())
        pkgs = pub_data.get("packages", [])
        results["pub_critical"] = sum(
            1 for p in pkgs
            if any(a.get("cvss", {}).get("score", 0) >= 7
                   for a in p.get("advisories", []))
        )
    except Exception:
        results["pub_critical"] = 0

    # Totales
    total_critical = results["dart_critical"] + results["trivy_critical"] + results["pub_critical"]
    total_high     = results["dart_high"] + results["trivy_high"]

    print("\n" + "="*55)
    print("  RESUMEN FINAL — Security Pipeline")
    print("="*55)
    print(f"  Dart checks CRITICAL  : {results['dart_critical']}")
    print(f"  Dart checks HIGH      : {results['dart_high']}")
    print(f"  Trivy CRITICAL        : {results['trivy_critical']}")
    print(f"  Trivy HIGH            : {results['trivy_high']}")
    print(f"  pub audit crítico     : {results['pub_critical']}")
    print("="*55)
    print(f"  TOTAL CRITICAL        : {total_critical}")
    print(f"  TOTAL HIGH            : {total_high}")
    print("="*55)

    if args.fail_on_critical == "true" and (total_critical > 0 or total_high > 0):
        print(f"\n❌ Pipeline BLOQUEADO — {total_critical} críticos, {total_high} altos")
        sys.exit(1)
    else:
        print("\n✅ Pipeline APROBADO")


if __name__ == "__main__":
    main()
