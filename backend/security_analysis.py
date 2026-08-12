from dataclasses import dataclass, field
from typing import Optional

@dataclass
class SecurityFinding:
    severity: str          # 'high', 'medium', 'low'
    finding: str           # human-readable description
    file: str              # filename that triggered it
    recommendation: str    # what to do about it

@dataclass
class SecurityResult:
    risk_level: str                    # 'none', 'low', 'medium', 'high'
    findings: list[SecurityFinding] = field(default_factory=list)
    score: int = 100                   # 0-100 (100 = no issues)

def analyze_security(contents: list[dict]) -> SecurityResult:
    if not contents:
        return SecurityResult(risk_level="none", findings=[], score=100)

    item_names = [item.get("name", "") for item in contents]
    findings = []
    penalty = 0

    high_sec_exact = {".env", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials.json", "service-account.json", "serviceaccountkey.json"}
    medium_sec_exact = {".htpasswd", ".htaccess", "secrets.yml", "secrets.yaml", "secrets.json", "wp-config.php"}

    for name in item_names:
        name_lower = name.lower()

        # High severity
        if name_lower in high_sec_exact:
            if name_lower == ".env":
                findings.append(SecurityFinding(
                    severity="high",
                    finding="Committed environment file containing potential secrets",
                    file=name,
                    recommendation="Move secrets to environment variables. Add .env to .gitignore and use .env.example as a template."
                ))
            elif name_lower.startswith("id_"):
                findings.append(SecurityFinding(
                    severity="high",
                    finding="Private SSH key committed to repository",
                    file=name,
                    recommendation="Remove private key immediately from Git history. Use SSH agent or a secrets manager."
                ))
            else:
                findings.append(SecurityFinding(
                    severity="high",
                    finding="Potential credential file committed to repository",
                    file=name,
                    recommendation="Remove credential file from repository. Store secrets securely outside of version control."
                ))
            penalty += 30

        elif name_lower.endswith(".pem") or (name_lower.endswith(".key") and not name_lower.endswith(".pub")):
            findings.append(SecurityFinding(
                severity="high",
                finding="Private key or SSL certificate key committed to repository",
                file=name,
                recommendation="Remove key file from version control and rotate the key immediately."
            ))
            penalty += 30

        # Medium severity
        elif name_lower in medium_sec_exact or "_secret" in name_lower or "_password" in name_lower:
            findings.append(SecurityFinding(
                severity="medium",
                finding="Potential sensitive configuration file committed",
                file=name,
                recommendation="Verify this file does not contain hardcoded production credentials or API keys."
            ))
            penalty += 15

        # Low severity
        elif name_lower in {".npmrc", ".pypirc", "kubeconfig", "docker-config.json"}:
            findings.append(SecurityFinding(
                severity="low",
                finding="Package manager or auth config file present",
                file=name,
                recommendation="Ensure auth tokens or API keys are not hardcoded inside this file."
            ))
            penalty += 5

    final_score = max(0, 100 - penalty)

    if not findings:
        risk_level = "none"
    elif any(f.severity == "high" for f in findings):
        risk_level = "high"
    elif any(f.severity == "medium" for f in findings):
        risk_level = "medium"
    else:
        risk_level = "low"

    return SecurityResult(
        risk_level=risk_level,
        findings=findings,
        score=final_score
    )
