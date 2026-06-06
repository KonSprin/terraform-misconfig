"""
Scan Results Comparator
========================

Compares Checkov and ML scan results to analyze agreement, unique detections, and performance.
"""

import logging
from typing import Dict, List, Tuple
from collections import defaultdict

from rich.console import Console
from rich.table import Table

logger = logging.getLogger(__name__)
console = Console()


class ScanComparator:
    """Compares Checkov and ML scan results."""

    # Severity mapping
    SEVERITY_MAP = {
        # Checkov -> ML
        "CRITICAL": "High",
        "HIGH": "High",
        "MEDIUM": "Medium",
        "LOW": "Low",
        "INFO": "Low",
        "UNKNOWN": "Low",
    }

    def __init__(self):
        """Initialize comparator."""
        pass

    def compare_results(
        self,
        checkov_results: Dict,
        ml_results: Dict
    ) -> Dict:
        """
        Compare Checkov and ML scan results.

        Args:
            checkov_results: Checkov scan results dictionary
            ml_results: ML scan results dictionary

        Returns:
            Comparison dictionary with statistics and analysis
        """
        console.print("\n[bold blue]Comparing Checkov vs ML results...[/bold blue]")

        # Build resource maps for matching
        checkov_map = self._build_resource_map(checkov_results, source="checkov")
        ml_map = self._build_resource_map(ml_results, source="ml")

        # Get all unique resource names
        all_resources = set(checkov_map.keys()) | set(ml_map.keys())

        # Compare per resource
        matches = []
        both_flagged = []
        checkov_only = []
        ml_only = []
        neither_flagged = []

        for resource_name in all_resources:
            checkov_violation = checkov_map.get(resource_name)
            ml_prediction = ml_map.get(resource_name)

            match = {
                "resource": resource_name,
                "checkov": checkov_violation is not None,
                "ml": ml_prediction is not None,
                "checkov_severity": checkov_violation["severity"] if checkov_violation else None,
                "ml_risk": ml_prediction["risk_level"] if ml_prediction else None,
                "agreement": False,
            }

            # Check agreement
            if checkov_violation and ml_prediction:
                # Both flagged
                checkov_mapped = self.SEVERITY_MAP.get(checkov_violation["severity"], "Low")
                ml_risk = ml_prediction["risk_level"]
                
                match["agreement"] = (checkov_mapped == ml_risk)
                match["severity_match"] = match["agreement"]
                
                both_flagged.append(match)
                
            elif checkov_violation and not ml_prediction:
                # Checkov only
                match["checkov_details"] = checkov_violation
                checkov_only.append(match)
                
            elif ml_prediction and not checkov_violation:
                # ML only
                match["ml_details"] = ml_prediction
                ml_only.append(match)
                
            else:
                # Neither flagged (both passed)
                neither_flagged.append(match)

            matches.append(match)

        # Calculate agreement rate
        total_flagged = len(both_flagged) + len(checkov_only) + len(ml_only)
        agreement_count = len([m for m in both_flagged if m.get("agreement", False)])
        
        if total_flagged > 0:
            agreement_rate = agreement_count / total_flagged
        else:
            agreement_rate = 1.0  # No violations = full agreement

        # Build comparison result
        comparison = {
            "metadata": {
                "comparison_date": checkov_results.get("scan_date", ""),
                "repository": checkov_results.get("repository", ""),
                "checkov_duration": checkov_results.get("duration_seconds", 0),
                "ml_duration": ml_results.get("duration_seconds", 0),
            },
            "agreement": {
                "total_resources": len(all_resources),
                "both_flagged": len(both_flagged),
                "checkov_only": len(checkov_only),
                "ml_only": len(ml_only),
                "neither_flagged": len(neither_flagged),
                "agreement_rate": round(agreement_rate, 4),
                "severity_agreement": round(agreement_count / len(both_flagged), 4) if both_flagged else 1.0,
            },
            "speed": self._compare_speed(
                checkov_results.get("duration_seconds", 0),
                ml_results.get("duration_seconds", 0)
            ),
            "severity_comparison": self._compare_severity(checkov_results, ml_results),
            "detailed_matches": matches,
            "unique_detections": {
                "checkov_only": checkov_only,
                "ml_only": ml_only,
                "both_flagged": both_flagged,
            }
        }

        # Display summary
        self._display_comparison_summary(comparison)

        return comparison

    def _build_resource_map(self, results: Dict, source: str) -> Dict:
        """
        Build a map of resource_name -> violation/prediction.

        Args:
            results: Scan results dictionary
            source: "checkov" or "ml"

        Returns:
            Dictionary mapping resource names to their violations/predictions
        """
        resource_map = {}

        if source == "checkov":
            # Checkov violations
            for violation in results.get("violations", []):
                resource_name = violation.get("resource_name", "")
                if resource_name:
                    resource_map[resource_name] = violation

        elif source == "ml":
            # ML predictions (only High and Medium risk)
            for prediction in results.get("predictions", []):
                risk_level = prediction.get("risk_level", "Low")
                if risk_level in ["High", "Medium"]:
                    resource_name = prediction.get("full_resource_name", "")
                    if resource_name:
                        resource_map[resource_name] = prediction

        return resource_map

    def _compare_speed(self, checkov_duration: float, ml_duration: float) -> Dict:
        """Compare scan speed."""
        if ml_duration > 0:
            speedup = checkov_duration / ml_duration
        else:
            speedup = 1.0

        winner = "ML" if ml_duration < checkov_duration else "Checkov"
        if abs(checkov_duration - ml_duration) < 0.1:
            winner = "Tie"

        return {
            "checkov_seconds": round(checkov_duration, 2),
            "ml_seconds": round(ml_duration, 2),
            "speedup_factor": round(speedup, 2),
            "winner": winner
        }

    def _compare_severity(self, checkov_results: Dict, ml_results: Dict) -> Dict:
        """Compare severity distribution."""
        checkov_severity = checkov_results.get("severity_breakdown", {})
        ml_stats = ml_results.get("statistics", {})

        return {
            "checkov": {
                "critical": checkov_severity.get("CRITICAL", 0),
                "high": checkov_severity.get("HIGH", 0),
                "medium": checkov_severity.get("MEDIUM", 0),
                "low": checkov_severity.get("LOW", 0),
            },
            "ml": {
                "high": ml_stats.get("high_risk", 0),
                "medium": ml_stats.get("medium_risk", 0),
                "low": ml_stats.get("low_risk", 0),
            }
        }

    def _display_comparison_summary(self, comparison: Dict):
        """Display comparison summary in console."""
        agreement = comparison["agreement"]
        speed = comparison["speed"]

        # Agreement table
        table = Table(title="Comparison Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")

        table.add_row("Total resources", str(agreement["total_resources"]))
        table.add_row("Both flagged", f"[yellow]{agreement['both_flagged']}[/yellow]")
        table.add_row("Checkov only", f"[blue]{agreement['checkov_only']}[/blue]")
        table.add_row("ML only", f"[green]{agreement['ml_only']}[/green]")
        table.add_row("Neither flagged", str(agreement["neither_flagged"]))
        table.add_row("Agreement rate", f"{agreement['agreement_rate']*100:.1f}%")

        console.print(table)

        # Speed comparison
        console.print("\n[bold]Speed Comparison:[/bold]")
        console.print(f"  Checkov: {speed['checkov_seconds']}s")
        console.print(f"  ML: {speed['ml_seconds']}s")
        console.print(f"  Speedup: {speed['speedup_factor']}x ([bold]{speed['winner']} wins[/bold])")

    def compare_multiple(self, comparisons: List[Dict]) -> Dict:
        """
        Aggregate statistics across multiple repository comparisons.

        Args:
            comparisons: List of comparison dictionaries

        Returns:
            Aggregated statistics
        """
        if not comparisons:
            return {}

        total_repos = len(comparisons)
        
        # Aggregate metrics
        total_resources = sum(c["agreement"]["total_resources"] for c in comparisons)
        total_both = sum(c["agreement"]["both_flagged"] for c in comparisons)
        total_checkov_only = sum(c["agreement"]["checkov_only"] for c in comparisons)
        total_ml_only = sum(c["agreement"]["ml_only"] for c in comparisons)
        
        avg_agreement = sum(c["agreement"]["agreement_rate"] for c in comparisons) / total_repos
        avg_checkov_time = sum(c["speed"]["checkov_seconds"] for c in comparisons) / total_repos
        avg_ml_time = sum(c["speed"]["ml_seconds"] for c in comparisons) / total_repos
        avg_speedup = avg_checkov_time / avg_ml_time if avg_ml_time > 0 else 1.0

        # Aggregate severity counts
        total_checkov_violations = sum(
            c["severity_comparison"]["checkov"]["critical"] +
            c["severity_comparison"]["checkov"]["high"] +
            c["severity_comparison"]["checkov"]["medium"] +
            c["severity_comparison"]["checkov"]["low"]
            for c in comparisons
        )
        
        total_ml_violations = sum(
            c["severity_comparison"]["ml"]["high"] +
            c["severity_comparison"]["ml"]["medium"]
            for c in comparisons
        )

        return {
            "summary": {
                "total_repositories": total_repos,
                "total_resources": total_resources,
                "avg_agreement_rate": round(avg_agreement, 4),
            },
            "detection_comparison": {
                "both_detected": total_both,
                "checkov_only": total_checkov_only,
                "ml_only": total_ml_only,
                "checkov_total_violations": total_checkov_violations,
                "ml_total_violations": total_ml_violations,
            },
            "speed_comparison": {
                "avg_checkov_seconds": round(avg_checkov_time, 2),
                "avg_ml_seconds": round(avg_ml_time, 2),
                "avg_speedup_factor": round(avg_speedup, 2),
            }
        }

    def analyze_unique_detections(self, comparison: Dict, top_n: int = 10) -> Dict:
        """
        Analyze unique detections by each tool.

        Args:
            comparison: Comparison dictionary
            top_n: Number of top detections to return

        Returns:
            Analysis of unique detections
        """
        checkov_only = comparison["unique_detections"]["checkov_only"]
        ml_only = comparison["unique_detections"]["ml_only"]

        # Count by check type for Checkov
        checkov_counts = defaultdict(int)
        for item in checkov_only:
            if "checkov_details" in item:
                check_id = item["checkov_details"].get("check_id", "Unknown")
                checkov_counts[check_id] += 1

        # Count by risk pattern for ML
        ml_counts = defaultdict(int)
        for item in ml_only:
            if "ml_details" in item:
                # Group by features fired
                features = item["ml_details"].get("features_fired", [])
                if features:
                    pattern = ", ".join(sorted(features[:2]))  # First 2 features
                    ml_counts[pattern] += 1

        # Sort and get top N
        top_checkov = sorted(checkov_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
        top_ml = sorted(ml_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]

        return {
            "checkov_unique_patterns": [
                {"check_id": k, "count": v} for k, v in top_checkov
            ],
            "ml_unique_patterns": [
                {"pattern": k, "count": v} for k, v in top_ml
            ],
            "checkov_unique_total": len(checkov_only),
            "ml_unique_total": len(ml_only),
        }
