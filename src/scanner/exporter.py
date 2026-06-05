"""
Data Exporter
=============

Exports scan results to various formats (JSON, CSV, Markdown).
"""

import json
import logging
from pathlib import Path
from typing import List, Dict
from datetime import datetime

import pandas as pd
from rich.console import Console

logger = logging.getLogger(__name__)
console = Console()


class DataExporter:
    """Exports scan results to multiple formats."""

    def __init__(self, output_dir: str = "data/results"):
        """
        Initialize data exporter.

        Args:
            output_dir: Directory to save exported files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_json(
        self, data: Dict, filename: str, pretty: bool = True
    ) -> Path:
        """
        Export data to JSON file.

        Args:
            data: Data to export
            filename: Output filename
            pretty: Use pretty printing

        Returns:
            Path to exported file
        """
        output_path = self.output_dir / filename

        try:
            with open(output_path, "w", encoding="utf-8") as f:
                if pretty:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                else:
                    json.dump(data, f, ensure_ascii=False)

            console.print(f"[green]✓[/green] Exported JSON: {output_path}")
            logger.info(f"Exported JSON to {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Failed to export JSON: {e}")
            console.print(f"[red]✗[/red] Failed to export JSON: {e}")
            raise

    def export_scan_results_json(self, scan_results: List[Dict]) -> Path:
        """
        Export Checkov scan results to JSON.

        Args:
            scan_results: List of scan results

        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"checkov_scans_{timestamp}.json"

        data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_repositories": len(scan_results),
                "scanner": "Checkov",
            },
            "results": scan_results,
        }

        return self.export_json(data, filename)

    def export_violations_csv(self, scan_results: List[Dict]) -> Path:
        """
        Export violations to CSV format.

        Args:
            scan_results: List of scan results

        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"violations_{timestamp}.csv"
        output_path = self.output_dir / filename

        try:
            # Flatten violations from all repos
            rows = []
            
            for result in scan_results:
                repo_name = result["repository"]
                repo_stars = result.get("repository_metadata", {}).get("stars", 0)
                
                for violation in result["violations"]:
                    rows.append({
                        "repository": repo_name,
                        "repo_stars": repo_stars,
                        "check_id": violation["check_id"],
                        "check_name": violation["check_name"],
                        "severity": violation["severity"],
                        "resource_type": violation["resource_type"],
                        "resource_name": violation["resource_name"],
                        "file_path": violation["file_path"],
                        "file_line_range": str(violation["file_line_range"]),
                        "description": violation["description"],
                    })

            # Create DataFrame and export
            if rows:
                df = pd.DataFrame(rows)
                df.to_csv(output_path, index=False, encoding="utf-8")
                console.print(f"[green]✓[/green] Exported CSV: {output_path}")
                logger.info(f"Exported {len(rows)} violations to CSV")
            else:
                console.print("[yellow]⚠[/yellow] No violations to export")
                return None

            return output_path

        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            console.print(f"[red]✗[/red] Failed to export CSV: {e}")
            raise

    def export_summary_csv(self, scan_results: List[Dict]) -> Path:
        """
        Export summary statistics to CSV.

        Args:
            scan_results: List of scan results

        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"summary_{timestamp}.csv"
        output_path = self.output_dir / filename

        try:
            rows = []
            
            for result in scan_results:
                stats = result["statistics"]
                severity = result["severity_breakdown"]
                metadata = result.get("repository_metadata", {})
                
                rows.append({
                    "repository": result["repository"],
                    "stars": metadata.get("stars", 0),
                    "size_mb": metadata.get("size_mb", 0),
                    "tf_files": result["terraform_files_scanned"],
                    "duration_seconds": result["duration_seconds"],
                    "total_checks": stats["total_checks"],
                    "passed": stats["passed"],
                    "failed": stats["failed"],
                    "skipped": stats["skipped"],
                    "pass_rate": stats["pass_rate"],
                    "critical": severity.get("CRITICAL", 0),
                    "high": severity.get("HIGH", 0),
                    "medium": severity.get("MEDIUM", 0),
                    "low": severity.get("LOW", 0),
                    "info": severity.get("INFO", 0),
                })

            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False, encoding="utf-8")
            
            console.print(f"[green]✓[/green] Exported summary CSV: {output_path}")
            logger.info(f"Exported summary for {len(rows)} repositories")
            
            return output_path

        except Exception as e:
            logger.error(f"Failed to export summary CSV: {e}")
            console.print(f"[red]✗[/red] Failed to export summary CSV: {e}")
            raise

    def export_markdown_report(
        self,
        scan_results: List[Dict],
        top_violations: List[Dict],
        language: str = "pl",
    ) -> Path:
        """
        Export results as Markdown report.

        Args:
            scan_results: List of scan results
            top_violations: List of top violations
            language: Report language ('pl' for Polish, 'en' for English)

        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"raport_skanowania_{timestamp}.md" if language == "pl" else f"scan_report_{timestamp}.md"
        output_path = self.output_dir / filename

        try:
            report = self._generate_markdown_report(
                scan_results, top_violations, language
            )

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)

            console.print(f"[green]✓[/green] Exported Markdown report: {output_path}")
            logger.info(f"Exported Markdown report to {output_path}")
            
            return output_path

        except Exception as e:
            logger.error(f"Failed to export Markdown report: {e}")
            console.print(f"[red]✗[/red] Failed to export Markdown: {e}")
            raise

    def _generate_markdown_report(
        self,
        scan_results: List[Dict],
        top_violations: List[Dict],
        language: str,
    ) -> str:
        """Generate Markdown report content."""
        
        if language == "pl":
            return self._generate_polish_report(scan_results, top_violations)
        else:
            return self._generate_english_report(scan_results, top_violations)

    def _generate_polish_report(
        self, scan_results: List[Dict], top_violations: List[Dict]
    ) -> str:
        """Generate Polish language report."""
        
        # Calculate aggregate statistics
        total_repos = len(scan_results)
        total_tf_files = sum(r["terraform_files_scanned"] for r in scan_results)
        total_checks = sum(r["statistics"]["total_checks"] for r in scan_results)
        total_passed = sum(r["statistics"]["passed"] for r in scan_results)
        total_failed = sum(r["statistics"]["failed"] for r in scan_results)
        total_duration = sum(r["duration_seconds"] for r in scan_results)
        
        avg_pass_rate = (total_passed / total_checks * 100) if total_checks > 0 else 0
        
        # Severity totals
        severity_totals = {
            "CRITICAL": 0,
            "HIGH": 0,
            "MEDIUM": 0,
            "LOW": 0,
            "INFO": 0,
        }
        
        for result in scan_results:
            for severity, count in result["severity_breakdown"].items():
                if severity in severity_totals:
                    severity_totals[severity] += count

        # Generate report
        report = f"""# Raport Analizy Bezpieczeństwa Terraform

**Data wygenerowania:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**Narzędzie:** Checkov  
**Projekt:** Wykrywanie błędów konfiguracji w plikach Terraform

---

## Podsumowanie Wykonawcze

Przeprowadzono analizę bezpieczeństwa **{total_repos} repozytoriów** Terraform pobranych z GitHub, 
zawierających łącznie **{total_tf_files} plików .tf**. Użyto narzędzia Checkov do statycznej 
analizy kodu pod kątem błędów konfiguracji (misconfigurations) i luk w zabezpieczeniach.

### Statystyki Ogólne

| Metryka | Wartość |
|---------|---------|
| Przeskanowane repozytoria | {total_repos} |
| Pliki Terraform (.tf) | {total_tf_files} |
| Łącznie sprawdzeń | {total_checks:,} |
| Sprawdzenia zaliczone | {total_passed:,} ({total_passed/total_checks*100:.1f}%) |
| Sprawdzenia niezaliczone | {total_failed:,} ({total_failed/total_checks*100:.1f}%) |
| Średni wskaźnik zaliczalności | {avg_pass_rate:.1f}% |
| Całkowity czas skanowania | {total_duration:.1f}s |
| Średni czas na repozytorium | {total_duration/total_repos:.1f}s |

---

## Wykryte Naruszenia według Wagi

Checkov klasyfikuje błędy konfiguracji według poziomu wagi (severity). Poniżej przedstawiono 
rozkład wykrytych naruszeń:

| Waga | Liczba Naruszeń | Opis |
|------|----------------|------|
| **KRYTYCZNA** | {severity_totals['CRITICAL']} | Krytyczne luki wymagające natychmiastowej naprawy |
| **WYSOKA** | {severity_totals['HIGH']} | Poważne problemy bezpieczeństwa |
| **ŚREDNIA** | {severity_totals['MEDIUM']} | Umiarkowane zagrożenia |
| **NISKA** | {severity_totals['LOW']} | Mniejsze problemy i najlepsze praktyki |
| **INFO** | {severity_totals['INFO']} | Informacyjne ostrzeżenia |

**Suma:** {sum(severity_totals.values())} naruszeń

### Wizualizacja Rozkładu

```
CRITICAL: {'█' * (severity_totals['CRITICAL'] // 10 or 1)} ({severity_totals['CRITICAL']})
HIGH:     {'█' * (severity_totals['HIGH'] // 10 or 1)} ({severity_totals['HIGH']})
MEDIUM:   {'█' * (severity_totals['MEDIUM'] // 10 or 1)} ({severity_totals['MEDIUM']})
LOW:      {'█' * (severity_totals['LOW'] // 10 or 1)} ({severity_totals['LOW']})
```

---

## Top 10 Najczęstszych Naruszeń

Poniższa tabela przedstawia 10 najczęściej występujących błędów konfiguracji 
wykrytych przez Checkov:

| # | Check ID | Nazwa | Waga | Wystąpienia | Repozytoria |
|---|----------|-------|------|-------------|-------------|
"""

        # Add top violations
        for i, violation in enumerate(top_violations[:10], 1):
            report += f"| {i} | `{violation['check_id']}` | {violation['check_name']} | {violation['severity']} | {violation['count']} | {violation['repo_count']} |\n"

        report += f"""
---

## Szczegółowe Wyniki według Repozytoriów

### Podsumowanie Tabelaryczne

| Repozytorium | Pliki .tf | Sprawdzenia | Zaliczone | Niezaliczone | Wskaźnik | Czas [s] |
|--------------|-----------|-------------|-----------|--------------|----------|----------|
"""

        # Add per-repo summaries
        for result in scan_results:
            stats = result["statistics"]
            repo = result["repository"]
            
            report += f"| {repo} | {result['terraform_files_scanned']} | {stats['total_checks']} | {stats['passed']} | {stats['failed']} | {stats['pass_rate']*100:.1f}% | {result['duration_seconds']:.1f} |\n"

        report += """

---

## Przykładowe Naruszenia

### Przykład 1: Niezabezpieczona Grupa Bezpieczeństwa (Security Group)

Jednym z najczęstszych problemów jest otwarcie portów SSH (22) lub RDP (3389) 
dla całego Internetu (0.0.0.0/0):

```hcl
resource "aws_security_group" "example" {
  name = "allow_ssh"
  
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # ⚠️ NIEBEZPIECZNE
  }
}
```

**Rozwiązanie:** Ograniczenie dostępu do konkretnych adresów IP:

```hcl
cidr_blocks = ["10.0.0.0/8"]  # ✓ Tylko sieć wewnętrzna
```

### Przykład 2: Publiczny Bucket S3

```hcl
resource "aws_s3_bucket" "data" {
  bucket = "company-data"
  acl    = "public-read"  # ⚠️ NIEBEZPIECZNE
}
```

**Rozwiązanie:** Użycie prywatnego ACL:

```hcl
acl = "private"  # ✓ Bezpieczne
```

---

## Wnioski

### Kluczowe Obserwacje

1. **Wysoki odsetek naruszeń:** {total_failed/total_checks*100:.1f}% sprawdzeń nie zostało zaliczonych, 
   co wskazuje na znaczną potrzebę poprawy praktyk bezpieczeństwa w kodzie IaC.

2. **Najczęstsze problemy:** Błędy konfiguracji dotyczą głównie:
   - Otwartych grup bezpieczeństwa (security groups)
   - Publicznych zasobów (S3, RDS)
   - Braku szyfrowania
   - Zbyt szerokich uprawnień IAM

3. **Automatyzacja kluczowa:** Narzędzie Checkov skutecznie wykrywa błędy konfiguracji 
   przed wdrożeniem, co jest kluczowe dla podejścia DevSecOps.

### Zalecenia

1. **Integracja z CI/CD:** Włączenie Checkov do pipeline'u CI/CD zapobiegnie 
   wdrożeniu zasobów z krytycznymi lukami.

2. **Custom Policies:** Tworzenie niestandardowych polityk w Pythonie lub YAML 
   dla specyficznych wymagań organizacji.

3. **Szkolenia:** Edukacja zespołów DevOps w zakresie bezpieczeństwa IaC.

4. **Przyszłość - ML:** Integracja modeli uczenia maszynowego może poprawić 
   wykrywanie nietypowych wzorców konfiguracji.

---

## Metodologia

### Proces Skanowania

1. **Wyszukiwanie repozytoriów:** Użyto GitHub API do wyszukania repozytoriów 
   Terraform z filtrowaniem według liczby gwiazdek (min. 50 ⭐).

2. **Klonowanie:** Shallow clone (depth=1) repozytoriów w celu oszczędności czasu i przestrzeni.

3. **Skanowanie:** Uruchomienie Checkov z frameworkiem Terraform:
   ```bash
   checkov --directory <repo> --framework terraform --output json
   ```

4. **Analiza:** Przetworzenie wyników JSON i agregacja statystyk.

5. **Eksport:** Generowanie raportów w formatach JSON, CSV i Markdown.

### Narzędzia

- **Checkov** v3.2.533 - statyczna analiza kodu IaC
- **Python** 3.10+ - automatyzacja procesu
- **GitHub API** - wyszukiwanie repozytoriów
- **Git** - klonowanie repozytoriów

---

## Dane Surowe

Pełne dane w formacie JSON i CSV dostępne w katalogu `data/results/`.

### Pliki Wyjściowe

- `checkov_scans_*.json` - szczegółowe wyniki skanowania
- `violations_*.csv` - lista wszystkich naruszeń
- `summary_*.csv` - podsumowanie statystyk
- `raport_skanowania_*.md` - ten raport

---

**Koniec raportu**

*Wygenerowano automatycznie przez Terraform Security Scanner*  
*Projekt badawczy: Cloud Safety - Uniwersytet*
"""

        return report

    def _generate_english_report(
        self, scan_results: List[Dict], top_violations: List[Dict]
    ) -> str:
        """Generate English language report (placeholder for future)."""
        return "English report not implemented yet. Use language='pl' for Polish report."

    def export_all(
        self,
        scan_results: List[Dict],
        top_violations: List[Dict],
        language: str = "pl",
    ) -> Dict[str, Path]:
        """
        Export all formats at once.

        Args:
            scan_results: List of scan results
            top_violations: List of top violations
            language: Report language

        Returns:
            Dictionary of format -> path mappings
        """
        console.print("\n[bold blue]Exporting results...[/bold blue]")

        exports = {}

        # Export JSON
        exports["json"] = self.export_scan_results_json(scan_results)

        # Export CSVs
        exports["violations_csv"] = self.export_violations_csv(scan_results)
        exports["summary_csv"] = self.export_summary_csv(scan_results)

        # Export Markdown report
        exports["markdown"] = self.export_markdown_report(
            scan_results, top_violations, language
        )

        console.print("\n[bold green]✓ All exports completed[/bold green]")

        return exports
