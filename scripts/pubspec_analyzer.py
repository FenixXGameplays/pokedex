#!/usr/bin/env python3
"""
pubspec_analyzer.py
Analiza pubspec.yaml + pubspec.lock y genera un informe completo con:
  - Inventario de todos los paquetes (directos + transitivos)
  - Versiones instaladas vs. última disponible en pub.dev
  - Vulnerabilidades conocidas via OSV API (base de datos de Google)
  - Guía de remediación específica por tipo de vulnerabilidad Flutter
  - Detección de paquetes abandonados o sin mantenimiento
"""

import json
import sys
import argparse
import urllib.request
import urllib.error
import re
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict


# ── Base de conocimiento de remediación Flutter ──────────────
FLUTTER_REMEDIATION = {
    "CWE-79": {
        "title": "Cross-Site Scripting (XSS)",
        "flutter_context": "Relevante en Flutter Web. El WebView puede ser vulnerable si renderiza HTML de fuentes externas.",
        "steps": [
            "Actualiza webview_flutter a la última versión estable.",
            "Sanitiza cualquier contenido HTML antes de pasarlo al WebView.",
            "Usa InAppWebView con settings.javaScriptEnabled=false si no necesitas JS.",
            "Valida y escapa inputs del usuario antes de inyectarlos en contenido web.",
        ],
        "code": """// ❌ Vulnerable
controller.loadHtmlString(userInput);

// ✅ Correcto — sanitiza primero
final sanitized = HtmlEscape().convert(userInput);
controller.loadHtmlString('<p>$sanitized</p>');""",
    },
    "CWE-295": {
        "title": "Verificación de certificado TLS incorrecta",
        "flutter_context": "Ocurre cuando se desactiva la verificación TLS en HttpClient o Dio para 'solucionar' errores de certificado.",
        "steps": [
            "Nunca retornes true en badCertificateCallback.",
            "Para desarrollo local, usa un certificado autofirmado confiable.",
            "Implementa certificate pinning en producción con el paquete ssl_pinning_plugin.",
            "Si usas Dio, configura el certificado correctamente en el contexto de seguridad.",
        ],
        "code": """// ❌ Vulnerable
(dio.httpClientAdapter as DefaultHttpClientAdapter).onHttpClientCreate = (client) {
  client.badCertificateCallback = (cert, host, port) => true;
  return client;
};

// ✅ Correcto — certificate pinning
SecurityContext context = SecurityContext.defaultContext;
context.setTrustedCertificatesBytes(certBytes);
final client = HttpClient(context: context);""",
    },
    "CWE-312": {
        "title": "Almacenamiento de información sensible sin cifrar",
        "flutter_context": "SharedPreferences y hive sin cifrado almacenan datos en texto plano en el dispositivo.",
        "steps": [
            "Migra tokens/passwords a flutter_secure_storage (usa Keychain en iOS, Keystore en Android).",
            "Si usas Hive, activa el cifrado con HiveAES: Hive.openBox(encryptionCipher: HiveAesCipher(key)).",
            "Nunca almacenes contraseñas en texto plano, usa hash con bcrypt o argon2.",
            "Revisa qué datos guardas en SharedPreferences y clasifícalos por sensibilidad.",
        ],
        "code": """// ❌ Vulnerable
final prefs = await SharedPreferences.getInstance();
prefs.setString('auth_token', token);

// ✅ Correcto
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
const storage = FlutterSecureStorage();
await storage.write(key: 'auth_token', value: token);""",
    },
    "CWE-798": {
        "title": "Credenciales hardcodeadas",
        "flutter_context": "API keys en el código Dart son visibles tras descompilar el APK con herramientas como jadx.",
        "steps": [
            "Usa --dart-define para inyectar secretos en build time: flutter build apk --dart-define=API_KEY=xxx",
            "En el código: const apiKey = String.fromEnvironment('API_KEY');",
            "Para claves de Firebase, usa el archivo google-services.json/GoogleService-Info.plist (no las pongas en Dart).",
            "Restringe las claves de frontend por bundle ID, dominio o IP en la consola del proveedor.",
            "Añade *.env y archivos con secretos al .gitignore.",
        ],
        "code": """// ❌ Vulnerable
const apiKey = 'sk-xxxxxxxxxxxxxxxxxxxxxxxx';

// ✅ Correcto — inyectado en build time
const apiKey = String.fromEnvironment('API_KEY', defaultValue: '');

// Build:
// flutter build apk --dart-define=API_KEY=\$API_KEY""",
    },
    "CWE-319": {
        "title": "Transmisión en texto claro (HTTP)",
        "flutter_context": "Peticiones HTTP sin cifrar interceptables en redes públicas. Android bloquea cleartext por defecto desde API 28.",
        "steps": [
            "Usa siempre HTTPS en todas las URLs de tu app.",
            "Añade un interceptor en Dio para redirigir HTTP a HTTPS automáticamente.",
            "En Android, verifica que network_security_config.xml tenga cleartextTrafficPermitted=false.",
            "En iOS, asegúrate de que NSAllowsArbitraryLoads no esté en true en Info.plist.",
        ],
        "code": """// ❌ Vulnerable
final response = await dio.get('http://api.ejemplo.com/data');

// ✅ Correcto
final response = await dio.get('https://api.ejemplo.com/data');

// Interceptor para forzar HTTPS
dio.interceptors.add(InterceptorsWrapper(
  onRequest: (options, handler) {
    if (options.uri.scheme == 'http') {
      options.path = options.path.replaceFirst('http://', 'https://');
    }
    handler.next(options);
  },
));""",
    },
    "OUTDATED": {
        "title": "Paquete desactualizado",
        "flutter_context": "Las versiones antiguas de paquetes Flutter pueden contener vulnerabilidades corregidas en versiones posteriores.",
        "steps": [
            "Ejecuta 'flutter pub upgrade' para actualizar a la versión compatible más reciente.",
            "Para actualizar ignorando restricciones de versión: 'flutter pub upgrade --major-versions'.",
            "Revisa el CHANGELOG del paquete antes de actualizar versiones mayores.",
            "Usa 'flutter pub outdated' para ver qué paquetes tienen actualizaciones disponibles.",
        ],
        "code": """# Ver paquetes desactualizados
flutter pub outdated

# Actualizar compatible (sin breaking changes)
flutter pub upgrade

# Actualizar a versiones mayores (puede haber breaking changes)
flutter pub upgrade --major-versions

# Actualizar un paquete específico
flutter pub upgrade nombre_paquete""",
    },
    "DEPENDENCY_VULNERABILITY": {
        "title": "Vulnerabilidad en dependencia pub.dev",
        "flutter_context": "Paquete con CVE conocido en la versión instalada.",
        "steps": [
            "Actualiza el paquete a la versión que corrige la vulnerabilidad.",
            "Si no hay fix disponible, evalúa un paquete alternativo.",
            "Ejecuta 'dart pub audit' regularmente o añádelo al pipeline CI/CD.",
            "Configura Dependabot en GitHub para recibir PRs automáticos de actualizaciones.",
        ],
        "code": """# Auditar dependencias
dart pub audit

# Ver versión que corrige la vulnerabilidad
dart pub outdated --json

# Actualizar paquete específico en pubspec.yaml
# Cambia: nombre_paquete: ^1.0.0
# Por:    nombre_paquete: ^1.2.3  (versión que incluye el fix)

# Luego:
flutter pub get""",
    },
}


@dataclass
class PackageInfo:
    name: str
    version_installed: str
    version_latest: str = ""
    version_constraint: str = ""
    is_direct: bool = False
    is_dev: bool = False
    source: str = "pub.dev"
    vulnerabilities: list = field(default_factory=list)
    is_outdated: bool = False
    is_deprecated: bool = False
    last_published: str = ""
    description: str = ""


@dataclass
class Vulnerability:
    id: str
    summary: str
    severity: str
    cvss: float
    cwe: list
    fixed_version: str
    published: str
    url: str


# ── Parsers pubspec ──────────────────────────────────────────

def parse_pubspec_yaml(path: str) -> dict:
    """Extrae dependencias directas del pubspec.yaml."""
    try:
        content = Path(path).read_text(errors="ignore")
    except Exception:
        return {"deps": {}, "dev_deps": {}}

    deps, dev_deps = {}, {}
    current = None
    for line in content.splitlines():
        stripped = line.strip()
        if stripped == "dependencies:":
            current = "deps"
        elif stripped == "dev_dependencies:":
            current = "dev_deps"
        elif stripped in ("flutter:", "environment:", "flutter_test:"):
            current = None
        elif current and ":" in stripped and not stripped.startswith("#"):
            parts = stripped.split(":", 1)
            name = parts[0].strip()
            ver  = parts[1].strip() if len(parts) > 1 else ""
            if name and not name.startswith("sdk") and ver not in ("", "null"):
                if current == "deps":
                    deps[name] = ver
                else:
                    dev_deps[name] = ver
    return {"deps": deps, "dev_deps": dev_deps}


def parse_pubspec_lock(path: str) -> dict[str, str]:
    """Extrae versiones exactas instaladas del pubspec.lock."""
    try:
        content = Path(path).read_text(errors="ignore")
    except Exception:
        return {}

    packages = {}
    current_pkg = None
    for line in content.splitlines():
        # Detectar nombre de paquete
        pkg_match = re.match(r"^  (\w[\w_-]*):\s*$", line)
        if pkg_match:
            current_pkg = pkg_match.group(1)
            continue
        # Detectar versión
        ver_match = re.match(r"^\s+version:\s+\"?([^\"\s]+)\"?", line)
        if ver_match and current_pkg:
            packages[current_pkg] = ver_match.group(1)
    return packages


# ── pub.dev API ──────────────────────────────────────────────

def fetch_pub_info(package: str) -> dict:
    """Consulta pub.dev API para obtener info del paquete."""
    url = f"https://pub.dev/api/packages/{package}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "flutter-security-scanner/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read())
    except Exception:
        return {}


def get_latest_version(pub_info: dict) -> str:
    return pub_info.get("latest", {}).get("version", "")


def get_description(pub_info: dict) -> str:
    return pub_info.get("latest", {}).get("pubspec", {}).get("description", "")[:120]


def get_last_published(pub_info: dict) -> str:
    published = pub_info.get("latest", {}).get("published", "")
    if not published:
        return ""
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return published[:10]


def is_deprecated(pub_info: dict) -> bool:
    return pub_info.get("latest", {}).get("pubspec", {}).get("deprecated", False)


# ── OSV API (Google Open Source Vulnerabilities) ─────────────

def fetch_osv_vulnerabilities(package: str, version: str) -> list[Vulnerability]:
    """Consulta OSV API para vulnerabilidades en el paquete/versión."""
    url = "https://api.osv.dev/v1/query"
    payload = json.dumps({
        "package": {"name": package, "ecosystem": "Pub"},
        "version": version,
    }).encode()
    try:
        req = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "flutter-security-scanner/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
    except Exception:
        return []

    vulns = []
    for v in data.get("vulns", []):
        # Extraer CVSS
        cvss = 0.0
        for sev in v.get("severity", []):
            if sev.get("type") == "CVSS_V3":
                score_str = sev.get("score", "")
                cvss_match = re.search(r"CVSS:[\d.]+/[^/]+(?:/[^/]+)*/AV:[^/]+/.*?(\d+\.\d+)$",
                                       score_str)
                if cvss_match:
                    cvss = float(cvss_match.group(1))
                elif score_str:
                    try:
                        cvss = float(score_str.split("/")[-1])
                    except Exception:
                        pass

        # Extraer versión fija
        fixed = ""
        for affected in v.get("affected", []):
            for rng in affected.get("ranges", []):
                for evt in rng.get("events", []):
                    if "fixed" in evt:
                        fixed = evt["fixed"]
                        break

        # Severidad simplificada
        if cvss >= 9.0:
            severity = "CRITICAL"
        elif cvss >= 7.0:
            severity = "HIGH"
        elif cvss >= 4.0:
            severity = "MEDIUM"
        elif cvss > 0:
            severity = "LOW"
        else:
            severity = "MEDIUM"  # default si no hay CVSS

        # CWEs
        cwes = []
        for ref in v.get("references", []):
            cwe_match = re.search(r"CWE-\d+", ref.get("url", ""))
            if cwe_match:
                cwes.append(cwe_match.group(0))
        for detail in v.get("details", "").split():
            if detail.startswith("CWE-"):
                cwes.append(detail.strip(".,)"))

        vulns.append(Vulnerability(
            id=v.get("id", ""),
            summary=v.get("summary", "")[:200],
            severity=severity,
            cvss=cvss,
            cwe=list(set(cwes)),
            fixed_version=fixed,
            published=v.get("published", "")[:10],
            url=f"https://osv.dev/vulnerability/{v.get('id','')}",
        ))

    return sorted(vulns, key=lambda x: -x.cvss)


# ── Comparador de versiones ──────────────────────────────────

def version_tuple(ver: str) -> tuple:
    """Convierte '1.2.3' en (1, 2, 3) para comparar."""
    try:
        return tuple(int(x) for x in re.sub(r"[^0-9.]", "", ver).split(".")[:3])
    except Exception:
        return (0, 0, 0)


def is_outdated(installed: str, latest: str) -> bool:
    if not installed or not latest:
        return False
    return version_tuple(installed) < version_tuple(latest)


# ── Scanner principal ────────────────────────────────────────

def scan_packages(pubspec_yaml: str, pubspec_lock: str,
                  max_packages: int = 60) -> list[PackageInfo]:
    print("📂 Leyendo pubspec.yaml y pubspec.lock...")
    yaml_data = parse_pubspec_yaml(pubspec_yaml)
    lock_data = parse_pubspec_lock(pubspec_lock)

    direct_deps = set(yaml_data["deps"].keys()) | set(yaml_data["dev_deps"].keys())
    constraints = {**yaml_data["deps"], **yaml_data["dev_deps"]}

    # Priorizar paquetes directos; luego transitivos hasta el límite
    all_packages = list(lock_data.items())
    direct_first = sorted(all_packages, key=lambda x: (0 if x[0] in direct_deps else 1, x[0]))
    packages_to_scan = direct_first[:max_packages]

    results = []
    total = len(packages_to_scan)

    for i, (name, version) in enumerate(packages_to_scan, 1):
        print(f"  [{i}/{total}] Escaneando {name} {version}...", flush=True)

        pub_info   = fetch_pub_info(name)
        latest_ver = get_latest_version(pub_info)
        vulns      = fetch_osv_vulnerabilities(name, version)

        pkg = PackageInfo(
            name=name,
            version_installed=version,
            version_latest=latest_ver,
            version_constraint=constraints.get(name, ""),
            is_direct=name in direct_deps,
            is_dev=name in yaml_data["dev_deps"],
            vulnerabilities=[asdict(v) for v in vulns],
            is_outdated=is_outdated(version, latest_ver),
            is_deprecated=is_deprecated(pub_info),
            last_published=get_last_published(pub_info),
            description=get_description(pub_info),
        )
        results.append(pkg)

    return results


# ── Generador de informe HTML ────────────────────────────────

SEV_STYLE = {
    "CRITICAL": ("🔴", "#fef2f2", "#dc2626", "#fca5a5"),
    "HIGH":     ("🟠", "#fff7ed", "#ea580c", "#fed7aa"),
    "MEDIUM":   ("🟡", "#fefce8", "#ca8a04", "#fde68a"),
    "LOW":      ("🟢", "#f0fdf4", "#16a34a", "#bbf7d0"),
    "INFO":     ("🔵", "#eff6ff", "#2563eb", "#bfdbfe"),
}


def badge(sev: str) -> str:
    icon, bg, color, border = SEV_STYLE.get(sev.upper(), ("⚪","#f9fafb","#6b7280","#e5e7eb"))
    return (f'<span style="background:{bg};color:{color};border:1px solid {border};'
            f'padding:2px 10px;border-radius:9999px;font-size:11px;font-weight:600">{icon} {sev}</span>')


def remediation_block(vuln_type: str) -> str:
    guide = FLUTTER_REMEDIATION.get(vuln_type)
    if not guide:
        return ""
    steps_html = "".join(f'<li style="margin:5px 0;color:#374151;font-size:13px">{s}</li>'
                         for s in guide["steps"])
    code_html = ""
    if guide.get("code"):
        code_html = (f'<div style="margin-top:10px"><pre style="background:#1e293b;color:#e2e8f0;'
                     f'padding:14px;border-radius:8px;font-size:12px;overflow-x:auto;margin:0">'
                     f'{guide["code"]}</pre></div>')
    return f"""
    <div style="background:#f0f9ff;border:1px solid #bae6fd;border-left:4px solid #0284c7;
                border-radius:8px;padding:14px;margin-top:10px">
        <div style="font-weight:600;color:#0369a1;margin-bottom:6px;font-size:13px">
            🛠 Remediación — {guide['title']}
        </div>
        <p style="margin:0 0 8px;font-size:12px;color:#0c4a6e">
            <b>Flutter:</b> {guide['flutter_context']}
        </p>
        <ul style="margin:0;padding-left:18px">{steps_html}</ul>
        {code_html}
    </div>"""


def package_card(pkg: PackageInfo) -> str:
    # Header color según estado
    has_vuln    = len(pkg.vulnerabilities) > 0
    is_critical = any(v["severity"] in ("CRITICAL","HIGH") for v in pkg.vulnerabilities)

    if is_critical:
        header_bg, header_border = "#fef2f2", "#fca5a5"
    elif has_vuln or pkg.is_outdated:
        header_bg, header_border = "#fff7ed", "#fed7aa"
    elif pkg.is_deprecated:
        header_bg, header_border = "#fefce8", "#fde68a"
    else:
        header_bg, header_border = "#f8fafc", "#e2e8f0"

    # Version badge
    version_html = f'<code style="background:#e2e8f0;color:#475569;padding:2px 6px;border-radius:4px;font-size:12px">{pkg.version_installed}</code>'
    if pkg.version_latest and pkg.is_outdated:
        version_html += (f' <span style="color:#ea580c;font-size:12px">→ '
                         f'<b>{pkg.version_latest}</b> disponible</span>')
    elif pkg.version_latest:
        version_html += (f' <span style="color:#16a34a;font-size:12px">✓ última versión</span>')

    # Tags
    tags = []
    if pkg.is_direct:
        tags.append('<span style="background:#ede9fe;color:#6d28d9;padding:1px 7px;border-radius:9999px;font-size:11px">directo</span>')
    if pkg.is_dev:
        tags.append('<span style="background:#e0f2fe;color:#0369a1;padding:1px 7px;border-radius:9999px;font-size:11px">dev</span>')
    if pkg.is_deprecated:
        tags.append('<span style="background:#fef9c3;color:#854d0e;padding:1px 7px;border-radius:9999px;font-size:11px">⚠️ deprecated</span>')
    tags_html = " ".join(tags)

    # Vulnerabilities
    vulns_html = ""
    if pkg.vulnerabilities:
        for v in pkg.vulnerabilities:
            cwe    = v["cwe"][0] if v["cwe"] else "DEPENDENCY_VULNERABILITY"
            rem    = remediation_block(cwe if cwe in FLUTTER_REMEDIATION else "DEPENDENCY_VULNERABILITY")
            cvss_s = f' · CVSS: <b>{v["cvss"]}</b>' if v["cvss"] else ""
            fix_s  = (f' · Fix: <code style="font-size:11px;background:#dcfce7;'
                      f'color:#166534;padding:1px 5px;border-radius:4px">'
                      f'>= {v["fixed_version"]}</code>') if v["fixed_version"] else " · Sin fix publicado"
            vulns_html += f"""
            <div style="margin-top:10px;padding:10px;background:#fff;
                        border:1px solid #e5e7eb;border-radius:6px">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                    {badge(v['severity'])}
                    <a href="{v['url']}" target="_blank"
                       style="font-weight:600;color:#111827;font-size:13px">{v['id']}</a>
                    <span style="font-size:12px;color:#6b7280">{cvss_s}{fix_s}</span>
                </div>
                <p style="margin:6px 0 0;font-size:13px;color:#374151">{v['summary']}</p>
                {rem}
            </div>"""
    elif pkg.is_outdated:
        rem = remediation_block("OUTDATED")
        vulns_html = f'<div style="margin-top:8px">{rem}</div>'

    description_html = (f'<p style="margin:4px 0 0;font-size:12px;color:#9ca3af">{pkg.description}</p>'
                        if pkg.description else "")
    pub_date = (f'<span style="font-size:11px;color:#9ca3af">publicado: {pkg.last_published}</span>'
                if pkg.last_published else "")

    return f"""
    <div style="background:{header_bg};border:1px solid {header_border};border-radius:10px;
                padding:14px;margin-bottom:12px">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px">
            <div>
                <span style="font-weight:700;color:#111827;font-size:14px">{pkg.name}</span>
                {tags_html}
                {pub_date}
                {description_html}
            </div>
            <div style="text-align:right">{version_html}</div>
        </div>
        {vulns_html}
    </div>"""


def generate_report(packages: list[PackageInfo], args) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Estadísticas
    total         = len(packages)
    with_vulns    = [p for p in packages if p.vulnerabilities]
    critical_pkgs = [p for p in packages if any(v["severity"] in ("CRITICAL","HIGH") for v in p.vulnerabilities)]
    outdated_pkgs = [p for p in packages if p.is_outdated and not p.vulnerabilities]
    deprecated    = [p for p in packages if p.is_deprecated]
    total_vulns   = sum(len(p.vulnerabilities) for p in packages)

    status       = "❌ ACCIÓN REQUERIDA" if critical_pkgs else ("⚠️ ADVERTENCIAS" if with_vulns else "✅ OK")
    status_color = "#dc2626" if critical_pkgs else ("#d97706" if with_vulns else "#16a34a")

    def pill(label, value, color="#374151", bg="#f1f5f9", border="#e2e8f0"):
        return f"""
        <div style="background:{bg};border:1px solid {border};border-radius:10px;
                    padding:12px 20px;text-align:center;min-width:100px">
            <div style="font-size:24px;font-weight:700;color:{color}">{value}</div>
            <div style="font-size:12px;color:{color};margin-top:2px">{label}</div>
        </div>"""

    # Secciones: primero vulnerables, luego desactualizados, luego el resto
    sorted_pkgs  = (
        sorted(with_vulns, key=lambda p: -max((v["cvss"] for v in p.vulnerabilities), default=0)) +
        sorted([p for p in packages if p.is_outdated and not p.vulnerabilities], key=lambda p: p.name) +
        sorted([p for p in packages if not p.vulnerabilities and not p.is_outdated], key=lambda p: p.name)
    )

    packages_html = "".join(package_card(p) for p in sorted_pkgs)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>📦 Flutter Package Security Report</title>
<style>
  * {{ box-sizing:border-box }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
         background:#f1f5f9;margin:0;padding:24px;color:#111827 }}
  h2,h3 {{ margin:0 }}
  pre {{ white-space:pre-wrap;word-break:break-all }}
  a {{ text-decoration:none }}
</style>
</head>
<body>
<div style="max-width:1000px;margin:0 auto">

  <!-- Header -->
  <div style="background:#fff;border-radius:14px;padding:24px 28px;margin-bottom:20px;border:1px solid #e5e7eb">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px">
      <div>
        <h2 style="font-size:20px">📦 Flutter Package Security Report</h2>
        <p style="margin:6px 0 0;color:#6b7280;font-size:13px">
          App: <b>{args.app_name}</b> &nbsp;|&nbsp;
          Branch: <b>{args.branch}</b> &nbsp;|&nbsp;
          Commit: <code style="background:#f1f5f9;padding:1px 5px;border-radius:4px;font-size:11px">{args.commit[:8]}</code>
        </p>
        <p style="margin:3px 0 0;color:#9ca3af;font-size:12px">{now}</p>
      </div>
      <div style="text-align:right">
        <div style="font-size:18px;font-weight:700;color:{status_color}">{status}</div>
        <div style="font-size:12px;color:#6b7280">{total} paquetes escaneados · OSV + pub.dev</div>
      </div>
    </div>
  </div>

  <!-- Pills -->
  <div style="display:flex;flex-wrap:wrap;gap:12px;margin-bottom:20px">
    {pill("Total paquetes", total)}
    {pill("Con vulnerabilidades", len(with_vulns),
          "#dc2626" if with_vulns else "#16a34a",
          "#fef2f2" if with_vulns else "#f0fdf4",
          "#fca5a5" if with_vulns else "#bbf7d0")}
    {pill("Críticos/Altos", len(critical_pkgs),
          "#dc2626" if critical_pkgs else "#16a34a",
          "#fef2f2" if critical_pkgs else "#f0fdf4",
          "#fca5a5" if critical_pkgs else "#bbf7d0")}
    {pill("Total CVEs", total_vulns,
          "#dc2626" if total_vulns else "#16a34a",
          "#fef2f2" if total_vulns else "#f0fdf4",
          "#fca5a5" if total_vulns else "#bbf7d0")}
    {pill("Desactualizados", len(outdated_pkgs),
          "#d97706" if outdated_pkgs else "#16a34a",
          "#fff7ed" if outdated_pkgs else "#f0fdf4",
          "#fed7aa" if outdated_pkgs else "#bbf7d0")}
    {pill("Deprecated", len(deprecated),
          "#854d0e" if deprecated else "#16a34a",
          "#fefce8" if deprecated else "#f0fdf4",
          "#fde68a" if deprecated else "#bbf7d0")}
  </div>

  <!-- Comandos rápidos -->
  <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;padding:16px 20px;margin-bottom:20px">
    <h3 style="font-size:13px;color:#1d4ed8;margin-bottom:8px">💡 Comandos de remediación rápida</h3>
    <pre style="margin:0;font-size:12px;color:#1e40af;background:transparent">flutter pub outdated                    # ver todos los paquetes con actualizaciones
flutter pub upgrade                     # actualizar sin breaking changes
flutter pub upgrade --major-versions    # actualizar incluyendo versiones mayores
dart pub audit                          # auditar vulnerabilidades conocidas
flutter pub deps                        # árbol completo de dependencias</pre>
  </div>

  <!-- Paquetes -->
  <div style="background:#fff;border-radius:12px;border:1px solid #e5e7eb;padding:20px">
    <h3 style="font-size:15px;margin-bottom:16px;color:#111827">
      📋 Inventario de paquetes
      <span style="font-size:12px;font-weight:400;color:#6b7280;margin-left:8px">
        ordenado por severidad
      </span>
    </h3>
    {packages_html}
  </div>

  <p style="text-align:center;font-size:12px;color:#9ca3af;margin-top:16px">
    Flutter Package Scanner · OSV + pub.dev API · {now}
  </p>
</div>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pubspec-yaml",  default="pubspec.yaml")
    parser.add_argument("--pubspec-lock",  default="pubspec.lock")
    parser.add_argument("--output",        default="security-reports/packages/packages-report.html")
    parser.add_argument("--json-output",   default="security-reports/packages/packages-report.json")
    parser.add_argument("--app-name",      default="Flutter App")
    parser.add_argument("--commit",        default="local")
    parser.add_argument("--branch",        default="local")
    parser.add_argument("--max-packages",  type=int, default=60)
    parser.add_argument("--fail-on-critical", default="true")
    args = parser.parse_args()

    packages = scan_packages(args.pubspec_yaml, args.pubspec_lock, args.max_packages)

    # Guardar JSON
    Path(args.json_output).parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "total": len(packages),
        "with_vulnerabilities": sum(1 for p in packages if p.vulnerabilities),
        "critical_high": sum(1 for p in packages if any(
            v["severity"] in ("CRITICAL","HIGH") for v in p.vulnerabilities)),
        "outdated": sum(1 for p in packages if p.is_outdated),
        "packages": [asdict(p) for p in packages],
    }
    Path(args.json_output).write_text(json.dumps(summary, indent=2))

    # Guardar HTML
    html = generate_report(packages, args)
    Path(args.output).write_text(html)

    print(f"\n{'='*55}")
    print(f"  Paquetes escaneados : {summary['total']}")
    print(f"  Con vulnerabilidades: {summary['with_vulnerabilities']}")
    print(f"  Críticos/Altos      : {summary['critical_high']}")
    print(f"  Desactualizados     : {summary['outdated']}")
    print(f"{'='*55}")
    print(f"  HTML → {args.output}")
    print(f"  JSON → {args.json_output}")

    if args.fail_on_critical == "true" and summary["critical_high"] > 0:
        print(f"\n❌ {summary['critical_high']} paquetes con vulnerabilidades CRITICAL/HIGH")
        sys.exit(1)
    print("✅ Escaneo completado")


if __name__ == "__main__":
    main()
