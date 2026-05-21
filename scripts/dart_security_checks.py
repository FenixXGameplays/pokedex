#!/usr/bin/env python3
"""
dart_security_checks.py
Checks de seguridad específicos para proyectos Flutter/Dart:
  - HTTP cleartext (URLs sin HTTPS)
  - Almacenamiento inseguro (SharedPreferences con datos sensibles)
  - Certificate pinning ausente
  - Permisos peligrosos en AndroidManifest.xml
  - Claves de API hardcodeadas
  - Uso de dart:io HttpClient sin verificación TLS
"""

import re
import json
import sys
import argparse
from pathlib import Path
from dataclasses import dataclass, field, asdict


@dataclass
class Finding:
    severity: str   # CRITICAL | HIGH | MEDIUM | LOW | INFO
    category: str
    message: str
    file: str
    line: int = 0
    snippet: str = ""
    recommendation: str = ""


# ── Patrones de detección ────────────────────────────────────

HTTP_PATTERNS = [
    (r'http://(?!localhost|127\.0\.0\.1|10\.|192\.168\.|0\.0\.0\.0)[a-zA-Z0-9]', "HIGH",
     "URL HTTP sin cifrar detectada — usar HTTPS"),
    (r'allowCleartext\s*=\s*true', "CRITICAL",
     "allowCleartextTraffic=true en configuración de red Android"),
    (r'NSAllowsArbitraryLoads\s*=.*true', "CRITICAL",
     "NSAllowsArbitraryLoads=true en Info.plist — deshabilita ATS"),
]

STORAGE_PATTERNS = [
    (r'SharedPreferences.*(?:password|token|secret|key|credential|auth)', "HIGH",
     "Dato sensible guardado en SharedPreferences (no cifrado)"),
    (r'prefs\.setString\([^,]*(?:password|token|secret|api_key)', "HIGH",
     "Contraseña/token guardado en SharedPreferences sin cifrar"),
    (r'File\(.*\)\.writeAsString.*(?:password|token|secret)', "MEDIUM",
     "Posible escritura de dato sensible en archivo sin cifrar"),
    (r'sqflite.*(?:password|token|secret).*plaintext', "MEDIUM",
     "Posible almacenamiento de secreto en SQLite sin cifrar"),
]

TLS_PATTERNS = [
    (r'badCertificateCallback.*return\s+true', "CRITICAL",
     "Verificación TLS desactivada — acepta cualquier certificado"),
    (r'SecurityContext.*setTrustedCertificates', "INFO",
     "Certificate pinning detectado — verificar que sea correcto"),
    (r'HttpClient\(\)(?!.*SecurityContext)', "MEDIUM",
     "HttpClient sin SecurityContext configurado — sin certificate pinning"),
    (r'ssl\.wrap_socket.*verify_mode.*CERT_NONE', "CRITICAL",
     "Verificación SSL desactivada explícitamente"),
]

SECRET_PATTERNS = [
    (r'(?i)(api_key|apikey|secret_key|private_key|access_token)\s*=\s*["\'][A-Za-z0-9+/=_\-]{16,}["\']',
     "CRITICAL", "Posible API key/secreto hardcodeado"),
    (r'(?i)password\s*=\s*["\'][^"\']{6,}["\']', "HIGH",
     "Posible contraseña hardcodeada"),
    (r'Bearer\s+[A-Za-z0-9\-_\.]+\.[A-Za-z0-9\-_\.]+\.[A-Za-z0-9\-_\.]+',
     "HIGH", "Token JWT hardcodeado en el código"),
    (r'AIza[0-9A-Za-z\-_]{35}', "CRITICAL", "Google API Key detectada"),
    (r'sk-[A-Za-z0-9]{48}', "CRITICAL", "OpenAI API Key detectada"),
]

INSECURE_CODE_PATTERNS = [
    (r'dart:html.*localStorage', "MEDIUM",
     "localStorage en Flutter Web — datos persistentes sin cifrar"),
    (r'\.deserialize\(.*untrusted', "HIGH",
     "Deserialización de datos no confiables"),
    (r'eval\(', "HIGH",
     "Uso de eval() — riesgo de ejecución de código arbitrario"),
    (r'Process\.run\(.*\$\{', "HIGH",
     "Posible inyección de comandos OS — variable en Process.run"),
    (r'debugPrint\(.*(?:password|token|secret|key)', "MEDIUM",
     "Log de dato sensible con debugPrint"),
    (r'print\(.*(?:password|token|secret|key)', "MEDIUM",
     "Log de dato sensible con print()"),
]

ANDROID_PERMISSIONS = {
    "CRITICAL": [],
    "HIGH": [
        "READ_SMS", "RECEIVE_SMS", "SEND_SMS",
        "READ_CALL_LOG", "PROCESS_OUTGOING_CALLS",
        "RECORD_AUDIO", "CAMERA",
        "ACCESS_FINE_LOCATION", "ACCESS_BACKGROUND_LOCATION",
        "READ_CONTACTS", "WRITE_CONTACTS",
        "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE",
    ],
    "MEDIUM": [
        "INTERNET", "ACCESS_NETWORK_STATE",
        "ACCESS_WIFI_STATE", "CHANGE_WIFI_STATE",
        "BLUETOOTH", "BLUETOOTH_ADMIN",
        "VIBRATE", "WAKE_LOCK",
    ],
}


def scan_dart_files(source_dir: str) -> list[Finding]:
    findings = []
    dart_files = list(Path(source_dir).rglob("*.dart"))

    all_patterns = [
        ("HTTP Cleartext",   HTTP_PATTERNS),
        ("Insecure Storage", STORAGE_PATTERNS),
        ("TLS/Certificate",  TLS_PATTERNS),
        ("Hardcoded Secret", SECRET_PATTERNS),
        ("Insecure Code",    INSECURE_CODE_PATTERNS),
    ]

    for dart_file in dart_files:
        try:
            lines = dart_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue

        for category, patterns in all_patterns:
            for pattern, severity, message in patterns:
                for i, line in enumerate(lines, 1):
                    if re.search(pattern, line, re.IGNORECASE):
                        findings.append(Finding(
                            severity=severity,
                            category=category,
                            message=message,
                            file=str(dart_file),
                            line=i,
                            snippet=line.strip()[:120],
                            recommendation=get_recommendation(category, message),
                        ))

    return findings


def scan_android_manifest(manifest_path: str) -> list[Finding]:
    findings = []
    if not Path(manifest_path).exists():
        return findings

    content = Path(manifest_path).read_text(errors="ignore")

    # Permisos peligrosos
    for severity, permissions in ANDROID_PERMISSIONS.items():
        if severity == "CRITICAL":
            continue
        for perm in permissions:
            if perm in content:
                findings.append(Finding(
                    severity=severity,
                    category="Android Permission",
                    message=f"Permiso {severity.lower()}: {perm}",
                    file=manifest_path,
                    recommendation=f"Evalúa si {perm} es estrictamente necesario. Declara el mínimo requerido.",
                ))

    # Flags peligrosos
    dangerous_flags = [
        (r'android:debuggable="true"',    "HIGH",    "debuggable=true en producción — expone la app a debugging remoto"),
        (r'android:allowBackup="true"',   "MEDIUM",  "allowBackup=true — los datos pueden extraerse via adb backup"),
        (r'android:exported="true"',      "MEDIUM",  "Componente exportado — verificar que requiera permisos apropiados"),
        (r'usesCleartextTraffic.*true',   "CRITICAL","usesCleartextTraffic=true — permite HTTP sin cifrar"),
    ]
    for pattern, severity, message in dangerous_flags:
        if re.search(pattern, content, re.IGNORECASE):
            findings.append(Finding(
                severity=severity,
                category="AndroidManifest",
                message=message,
                file=manifest_path,
                recommendation=get_recommendation("AndroidManifest", message),
            ))

    return findings


def scan_info_plist(plist_path: str) -> list[Finding]:
    findings = []
    if not Path(plist_path).exists():
        return findings

    content = Path(plist_path).read_text(errors="ignore")

    plist_checks = [
        (r'NSAllowsArbitraryLoads.*<true', "CRITICAL",
         "ATS desactivado — permite conexiones HTTP inseguras"),
        (r'NSExceptionDomains',            "MEDIUM",
         "Excepciones ATS configuradas — revisar dominios permitidos"),
        (r'NSFaceIDUsageDescription',      "INFO",
         "FaceID declarado — verificar uso apropiado"),
        (r'NSCameraUsageDescription',      "INFO",
         "Acceso a cámara declarado"),
        (r'NSLocationAlwaysUsageDescription', "MEDIUM",
         "Acceso a ubicación en segundo plano — justificar necesidad"),
    ]

    for pattern, severity, message in plist_checks:
        if re.search(pattern, content, re.IGNORECASE | re.DOTALL):
            findings.append(Finding(
                severity=severity,
                category="iOS Info.plist",
                message=message,
                file=plist_path,
                recommendation=get_recommendation("iOS", message),
            ))

    return findings


def get_recommendation(category: str, message: str) -> str:
    recs = {
        "HTTP Cleartext":    "Usa siempre HTTPS. Configura network_security_config.xml con cleartextTrafficPermitted=false.",
        "Insecure Storage":  "Usa flutter_secure_storage para datos sensibles en lugar de SharedPreferences.",
        "TLS/Certificate":   "Implementa certificate pinning con http_certificate_pinning o security_context.",
        "Hardcoded Secret":  "Usa flutter_dotenv o variables de entorno. Nunca hardcodees secretos en el código.",
        "Insecure Code":     "Revisa el patrón y aplica input sanitization.",
        "AndroidManifest":   "Revisa y minimiza permisos. Usa permisos granulares (ACCESS_COARSE_LOCATION vs FINE).",
        "iOS":               "Configura ATS correctamente. Solo excluye dominios con justificación documentada.",
    }
    return recs.get(category, "Revisa la documentación de seguridad de Flutter.")


def generate_pr_summary(findings: list[Finding], app_name: str) -> str:
    critical = [f for f in findings if f.severity == "CRITICAL"]
    high     = [f for f in findings if f.severity == "HIGH"]
    medium   = [f for f in findings if f.severity == "MEDIUM"]

    status = "❌ BLOQUEADO" if critical or high else ("⚠️ ADVERTENCIAS" if medium else "✅ APROBADO")

    lines = [
        f"## 🔐 Security Scan — {app_name}",
        f"**Estado:** {status}",
        "",
        f"| Severidad | Hallazgos |",
        f"|-----------|-----------|",
        f"| 🔴 CRITICAL | {len(critical)} |",
        f"| 🟠 HIGH | {len(high)} |",
        f"| 🟡 MEDIUM | {len(medium)} |",
        "",
    ]

    if critical:
        lines.append("### 🔴 Hallazgos críticos")
        for f in critical[:5]:
            lines.append(f"- **{f.category}**: {f.message} — `{f.file}:{f.line}`")
        lines.append("")

    if high:
        lines.append("### 🟠 Hallazgos HIGH")
        for f in high[:5]:
            lines.append(f"- **{f.category}**: {f.message} — `{f.file}:{f.line}`")
        lines.append("")

    lines.append("_Ver el artefacto **🔐-security-summary** para el reporte completo._")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir",        default="lib")
    parser.add_argument("--android-manifest",  default="android/app/src/main/AndroidManifest.xml")
    parser.add_argument("--info-plist",        default="ios/Runner/Info.plist")
    parser.add_argument("--output",            default="security-reports/dart-checks/dart-checks-report.json")
    parser.add_argument("--fail-on-critical",  default="true")
    parser.add_argument("--app-name",          default="Flutter App")
    args = parser.parse_args()

    print(f"🔍 Escaneando {args.source_dir}...")
    findings = []
    findings += scan_dart_files(args.source_dir)
    findings += scan_android_manifest(args.android_manifest)
    findings += scan_info_plist(args.info_plist)

    # Guardar reporte JSON
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    report = {
        "total": len(findings),
        "critical": sum(1 for f in findings if f.severity == "CRITICAL"),
        "high":     sum(1 for f in findings if f.severity == "HIGH"),
        "medium":   sum(1 for f in findings if f.severity == "MEDIUM"),
        "findings": [asdict(f) for f in findings],
    }
    with open(args.output, "w") as fp:
        json.dump(report, fp, indent=2)

    # PR summary markdown
    pr_md = generate_pr_summary(findings, args.app_name)
    pr_path = Path(args.output).parent.parent / "pr-summary.md"
    pr_path.write_text(pr_md)

    # Resumen en consola
    print(f"\n{'='*50}")
    print(f"  CRITICAL : {report['critical']}")
    print(f"  HIGH     : {report['high']}")
    print(f"  MEDIUM   : {report['medium']}")
    print(f"  TOTAL    : {report['total']}")
    print(f"{'='*50}")

    for f in findings:
        icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢", "INFO": "🔵"}.get(f.severity, "⚪")
        print(f"  {icon} [{f.severity}] {f.category} — {f.file}:{f.line}")
        print(f"       {f.message}")

    if args.fail_on_critical == "true" and (report["critical"] > 0 or report["high"] > 0):
        print(f"\n❌ Pipeline bloqueado: {report['critical']} CRITICAL, {report['high']} HIGH")
        sys.exit(1)
    else:
        print("\n✅ Checks completados.")


if __name__ == "__main__":
    main()
