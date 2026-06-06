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

    # ========== ML Export Methods ==========
    
    def export_ml_results(self, ml_results: Dict) -> Path:
        """
        Export ML predictions to JSON.
        
        Args:
            ml_results: ML scan results
            
        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ml_predictions_{timestamp}.json"
        
        return self.export_json(ml_results, filename)
    
    def export_comparison_json(self, comparison: Dict) -> Path:
        """
        Export comparison results to JSON.
        
        Args:
            comparison: Comparison results
            
        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"comparison_{timestamp}.json"
        
        return self.export_json(comparison, filename)
    
    def export_comparison_csv(self, comparison: Dict) -> Path:
        """
        Export comparison as CSV.
        
        Args:
            comparison: Comparison results
            
        Returns:
            Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"comparison_{timestamp}.csv"
        output_path = self.output_dir / filename
        
        try:
            # Flatten comparison data
            matches = comparison.get("detailed_matches", [])
            
            if not matches:
                console.print("[yellow]⚠[/yellow] No comparison data to export")
                return None
            
            rows = []
            for match in matches:
                rows.append({
                    "resource": match["resource"],
                    "checkov_flagged": match["checkov"],
                    "ml_flagged": match["ml"],
                    "checkov_severity": match.get("checkov_severity", ""),
                    "ml_risk": match.get("ml_risk", ""),
                    "agreement": match.get("agreement", False),
                })
            
            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False, encoding="utf-8")
            
            console.print(f"[green]✓[/green] Exported comparison CSV: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to export comparison CSV: {e}")
            return None
    
    def export_comparison_report(
        self, 
        comparison: Dict,
        aggregate_stats: Dict = None,
        language: str = "pl"
    ) -> Path:
        """
        Generate Polish comparison report.
        
        Args:
            comparison: Single comparison result
            aggregate_stats: Optional aggregate stats across multiple repos
            language: Report language
            
        Returns:
            Path to report file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"raport_porownania_{timestamp}.md" if language == "pl" else f"comparison_report_{timestamp}.md"
        output_path = self.output_dir / filename
        
        try:
            if language == "pl":
                report = self._generate_polish_comparison_report(comparison, aggregate_stats)
            else:
                report = self._generate_english_comparison_report(comparison, aggregate_stats)
            
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            
            console.print(f"[green]✓[/green] Exported comparison report: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to export comparison report: {e}")
            return None
    
    def _generate_polish_comparison_report(
        self, 
        comparison: Dict,
        aggregate_stats: Dict = None
    ) -> str:
        """Generate Polish comparison report."""
        
        meta = comparison["metadata"]
        agreement = comparison["agreement"]
        speed = comparison["speed"]
        severity = comparison["severity_comparison"]
        
        # Use aggregate stats if provided, otherwise use single comparison
        if aggregate_stats:
            total_repos = aggregate_stats["summary"]["total_repositories"]
            total_resources = aggregate_stats["summary"]["total_resources"]
            avg_agreement = aggregate_stats["summary"]["avg_agreement_rate"]
            total_checkov = aggregate_stats["detection_comparison"]["checkov_total_violations"]
            total_ml = aggregate_stats["detection_comparison"]["ml_total_violations"]
            avg_checkov_time = aggregate_stats["speed_comparison"]["avg_checkov_seconds"]
            avg_ml_time = aggregate_stats["speed_comparison"]["avg_ml_seconds"]
            avg_speedup = aggregate_stats["speed_comparison"]["avg_speedup_factor"]
        else:
            total_repos = 1
            total_resources = agreement["total_resources"]
            avg_agreement = agreement["agreement_rate"]
            total_checkov = sum(severity["checkov"].values())
            total_ml = sum(severity["ml"].values())
            avg_checkov_time = speed["checkov_seconds"]
            avg_ml_time = speed["ml_seconds"]
            avg_speedup = speed["speedup_factor"]
        
        report = f"""# Raport Porównania: Checkov vs ML

**Data wygenerowania:** {datetime.now().strftime("%Y-%m-%d %H:%M")}  
**Repozytoriów:** {total_repos}  
**Narzędzia:** Checkov vs Random Forest ML

---

## Podsumowanie Wykonawcze

Przeprowadzono porównanie dwóch metod wykrywania błędów konfiguracji Terraform:
- **Checkov** - analiza statyczna oparta na regułach (750+ polityk)
- **Random Forest ML** - uczenie maszynowe z 17 wskaźnikami bezpieczeństwa

### Kluczowe Wyniki

| Metryka | Checkov | ML | Różnica |
|---------|---------|----| --------|
| Średni czas skanowania | {avg_checkov_time:.1f}s | {avg_ml_time:.1f}s | ML **{avg_speedup:.1f}x szybszy** |
| Wykryte naruszenia | {total_checkov} | {total_ml} | {abs(total_checkov - total_ml)} |
| Wskaźnik zgodności | - | {avg_agreement*100:.1f}% | - |

**Wnioski:**
- ML skanuje znacznie szybciej ({avg_speedup:.1f}x przyspieszenie)
- {'Checkov' if total_checkov > total_ml else 'ML'} wykrywa więcej problemów
- Zgodność narzędzi: {avg_agreement*100:.1f}% ({"wysoka" if avg_agreement > 0.7 else "średnia" if avg_agreement > 0.5 else "niska"})

---

## Statystyki Zgodnościowe

### Wykrycia według Kategorii

| Kategoria | Liczba | Procent |
|-----------|--------|---------|
| Oba narzędzia wykryły | {agreement['both_flagged']} | {agreement['both_flagged']/total_resources*100:.1f}% |
| Tylko Checkov | {agreement['checkov_only']} | {agreement['checkov_only']/total_resources*100:.1f}% |
| Tylko ML | {agreement['ml_only']} | {agreement['ml_only']/total_resources*100:.1f}% |
| Żadne (oba OK) | {agreement['neither_flagged']} | {agreement['neither_flagged']/total_resources*100:.1f}% |

### Rozkład według Wagi

| Waga | Checkov | ML | Uwagi |
|------|---------|----| ------|
| Krytyczna/Wysoka | {severity['checkov']['critical'] + severity['checkov']['high']} | {severity['ml']['high']} | {"✓ Zgoda" if abs((severity['checkov']['critical'] + severity['checkov']['high']) - severity['ml']['high']) < 3 else "✗ Różnica"} |
| Średnia | {severity['checkov']['medium']} | {severity['ml']['medium']} | {"✓ Zgoda" if abs(severity['checkov']['medium'] - severity['ml']['medium']) < 5 else "✗ Różnica"} |
| Niska | {severity['checkov']['low']} | {severity['ml']['low']} | - |

---

## Porównanie Wydajności

### Czas Skanowania

```
Checkov:  {'█' * int(avg_checkov_time)}  {avg_checkov_time:.1f}s
ML:       {'█' * max(1, int(avg_ml_time))}  {avg_ml_time:.1f}s

Przyspieszenie: {avg_speedup:.1f}x
```

## Unikalne Wykrycia

Co wykrył tylko Checkov ({agreement['checkov_only']} przypadków)

Co wykrył tylko ML ({agreement['ml_only']} przypadków)

## Podsumowanie Techniczne

| Aspekt | Checkov | ML |
|--------|---------|-----|
| Metoda | Rule-based | Pattern-based (17 features) |
| Czas treningu | N/A | Jednorazowy |
| Czas skanowania | {avg_checkov_time:.1f}s | {avg_ml_time:.1f}s |
| Wykryte problemy | {total_checkov} | {total_ml} |
| False positives | Średnie | Niższe (obserwacja) |
| Explainability | Wysoka | Średnia |
| Maintenance | Community updates | Retraining needed |

---

## Metodologia

### Proces Porównania

1. **Identyczne dane wejściowe:** Te same repozytoria Terraform
2. **Niezależne skanowanie:** Checkov i ML działają osobno
3. **Mapowanie wyników:** Dopasowanie po nazwie zasobu
4. **Analiza zgodności:** Porównanie severity levels
5. **Agregacja:** Statystyki z {total_repos} {"repozytorium" if total_repos == 1 else "repozytoriów"}

### Mapowanie Severity

| Checkov | ML |
|---------|-----|
| CRITICAL, HIGH → | High |
| MEDIUM → | Medium |
| LOW, INFO → | Low |

"""
        
        return report
    
    def _generate_english_comparison_report(self, comparison: Dict, aggregate_stats: Dict = None) -> str:
        """Generate English comparison report (placeholder)."""
        return "English comparison report not implemented yet. Use language='pl' for Polish report."
