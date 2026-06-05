"""
Checkov Scanner Runner
======================

Runs Checkov security scans on Terraform repositories.
"""

import os
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from collections import defaultdict

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

logger = logging.getLogger(__name__)
console = Console()


class CheckovRunner:
    """Runs Checkov security scanner on Terraform code."""

    def __init__(
        self,
        frameworks: Optional[List[str]] = None,
        skip_checks: Optional[List[str]] = None,
        timeout: int = 300,
    ):
        """
        Initialize Checkov runner.

        Args:
            frameworks: List of frameworks to scan (default: ["terraform"])
            skip_checks: List of check IDs to skip
            timeout: Timeout per scan in seconds
        """
        self.frameworks = frameworks or ["terraform"]
        self.skip_checks = skip_checks or []
        self.timeout = timeout

        # Verify Checkov is installed
        self._verify_checkov()

    def _verify_checkov(self):
        """Verify that Checkov is installed and accessible."""
        try:
            result = subprocess.run(
                ["checkov", "--version"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            version = result.stdout.strip()
            logger.info(f"Checkov version: {version}")
            console.print(f"[green]✓[/green] Checkov installed: {version}")
        except (subprocess.SubprocessError, FileNotFoundError) as e:
            logger.error(f"Checkov not found: {e}")
            console.print("[red]✗[/red] Checkov not installed or not in PATH")
            raise RuntimeError(
                "Checkov not found. Install with: pip install checkov"
            )

    def scan_repository(
        self, repo_path: Path, repo_name: str
    ) -> Optional[Dict]:
        """
        Scan a repository with Checkov.

        Args:
            repo_path: Path to the repository
            repo_name: Name of the repository

        Returns:
            Scan results dictionary or None if failed
        """
        if not repo_path.exists():
            logger.error(f"Repository path does not exist: {repo_path}")
            return None

        console.print(f"\n[cyan]Scanning {repo_name} with Checkov...[/cyan]")
        start_time = datetime.now()

        try:
            # Build Checkov command - output to CLI JSON
            cmd = [
                "checkov",
                "--directory", str(repo_path.absolute()),  # Use absolute path
                "--framework", ",".join(self.frameworks),
                "--output", "cli",
            ]

            # Add skip checks if specified
            if self.skip_checks:
                cmd.extend(["--skip-check", ",".join(self.skip_checks)])

            logger.debug(f"Running command: {' '.join(cmd)}")

            # Run Checkov (don't set cwd since we're using absolute path)
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            # Combine stdout and stderr since Checkov outputs to both
            output = result.stdout + "\n" + result.stderr
            
            logger.debug(f"Checkov output length: {len(output)} chars")
            logger.debug(f"First 200 chars: {output[:200]}")
            
            # Parse CLI output to extract statistics
            scan_result = self._process_cli_output(
                output, result.stderr, repo_name, repo_path, duration
            )

            # Display summary
            self._display_summary(scan_result)

            console.print(
                f"[green]✓[/green] Scan completed in {duration:.1f}s"
            )

            return scan_result

        except subprocess.TimeoutExpired:
            logger.error(f"Checkov scan timed out for {repo_name}")
            console.print(
                f"[red]✗[/red] Scan timed out after {self.timeout}s"
            )
            return None

        except subprocess.SubprocessError as e:
            logger.error(f"Checkov scan failed for {repo_name}: {e}")
            console.print(f"[red]✗[/red] Scan failed: {e}")
            return None

    def _process_cli_output(
        self,
        stdout: str,
        stderr: str,
        repo_name: str,
        repo_path: Path,
        duration: float,
    ) -> Dict:
        """
        Process Checkov CLI output (simpler parsing).
        """
        import re
        
        # Count terraform files scanned
        tf_files = self._count_terraform_files(repo_path)
        
        # Parse summary from CLI output
        # Look for line like: "Passed checks: 23, Failed checks: 44, Skipped checks: 0"
        passed = 0
        failed = 0
        skipped = 0
        
        summary_pattern = r'Passed checks: (\d+), Failed checks: (\d+), Skipped checks: (\d+)'
        match = re.search(summary_pattern, stdout)
        if match:
            passed = int(match.group(1))
            failed = int(match.group(2))
            skipped = int(match.group(3))
        
        total_checks = passed + failed + skipped
        pass_rate = (passed / total_checks) if total_checks > 0 else 0
        
        scan_result = {
            "repository": repo_name,
            "scan_date": datetime.now().isoformat(),
            "duration_seconds": round(duration, 2),
            "terraform_files_scanned": tf_files,
            "statistics": {
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "total_checks": total_checks,
                "pass_rate": round(pass_rate, 4),
            },
            "violations": [],
            "passed_checks": [],
            "severity_breakdown": {
                "CRITICAL": 0,
                "HIGH": 0,
                "MEDIUM": 0,
                "LOW": 0,
                "INFO": 0,
                "UNKNOWN": failed,  # Count all failed as UNKNOWN for now
            },
        }
        
        # Parse individual failed checks from CLI output
        # Format: Check: CKV_AWS_20: "Description"
        #         FAILED for resource: aws_s3_bucket.example
        #         File: /main.tf:10-20
        
        lines = stdout.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            
            if line.strip().startswith("Check:"):
                # Parse check ID and name
                check_match = re.match(r'\s*Check:\s+(CKV[_A-Z0-9]+):\s+"([^"]+)"', line)
                if check_match:
                    check_id = check_match.group(1)
                    check_name = check_match.group(2)
                    
                    # Check if next line indicates FAILED
                    if i + 1 < len(lines) and "FAILED" in lines[i + 1]:
                        # Parse resource
                        resource_match = re.search(r'resource:\s+(\S+)', lines[i + 1])
                        resource_name = resource_match.group(1) if resource_match else ""
                        
                        # Parse file info
                        file_path = ""
                        file_range = []
                        if i + 2 < len(lines) and "File:" in lines[i + 2]:
                            file_match = re.search(r'File:\s+(/[^:]+):(\d+)-(\d+)', lines[i + 2])
                            if file_match:
                                file_path = file_match.group(1)
                                file_range = [int(file_match.group(2)), int(file_match.group(3))]
                        
                        # Determine severity based on keywords
                        severity = "MEDIUM"
                        if any(word in check_name.lower() for word in ['public', 'encryption', 'exposed', 'open']):
                            severity = "HIGH"
                        if any(word in check_name.lower() for word in ['secret', 'password', 'credential']):
                            severity = "CRITICAL"
                        
                        violation = {
                            "check_id": check_id,
                            "check_name": check_name,
                            "severity": severity,
                            "resource_type": resource_name.split('.')[0] if '.' in resource_name else "",
                            "resource_name": resource_name,
                            "file_path": file_path,
                            "file_line_range": file_range,
                            "description": check_name,
                            "check_class": "",
                            "guideline": "",
                        }
                        
                        scan_result["violations"].append(violation)
                        scan_result["severity_breakdown"][severity] += 1
                        scan_result["severity_breakdown"]["UNKNOWN"] -= 1
            
            i += 1
        
        return scan_result

    def _process_checkov_output(
        self,
        checkov_output: Dict,
        repo_name: str,
        repo_path: Path,
        duration: float,
    ) -> Dict:
        """
        Process Checkov JSON output into structured format.

        Args:
            checkov_output: Raw Checkov JSON output
            repo_name: Repository name
            repo_path: Repository path
            duration: Scan duration in seconds

        Returns:
            Processed scan results
        """
        # Extract summary statistics
        summary = checkov_output.get("summary", {})
        
        # Count terraform files scanned
        tf_files = self._count_terraform_files(repo_path)

        scan_result = {
            "repository": repo_name,
            "scan_date": datetime.now().isoformat(),
            "duration_seconds": round(duration, 2),
            "terraform_files_scanned": tf_files,
            "statistics": {
                "passed": summary.get("passed", 0),
                "failed": summary.get("failed", 0),
                "skipped": summary.get("skipped", 0),
                "total_checks": 0,
                "pass_rate": 0.0,
            },
            "violations": [],
            "passed_checks": [],
            "severity_breakdown": {
                "CRITICAL": 0,
                "HIGH": 0,
                "MEDIUM": 0,
                "LOW": 0,
                "INFO": 0,
                "UNKNOWN": 0,
            },
        }

        # Calculate totals
        stats = scan_result["statistics"]
        stats["total_checks"] = stats["passed"] + stats["failed"] + stats["skipped"]
        
        if stats["total_checks"] > 0:
            stats["pass_rate"] = round(
                stats["passed"] / stats["total_checks"], 4
            )

        # Process failed checks (violations)
        failed_checks = checkov_output.get("results", {}).get("failed_checks", [])
        
        for check in failed_checks:
            violation = {
                "check_id": check.get("check_id"),
                "check_name": check.get("check_name"),
                "check_class": check.get("check_class"),
                "severity": check.get("severity", "UNKNOWN"),
                "resource_type": check.get("resource"),
                "resource_name": check.get("resource_address", ""),
                "file_path": check.get("file_path", ""),
                "file_line_range": check.get("file_line_range", []),
                "guideline": check.get("guideline"),
                "description": check.get("description", ""),
            }
            scan_result["violations"].append(violation)
            
            # Update severity breakdown
            severity = violation["severity"]
            if severity in scan_result["severity_breakdown"]:
                scan_result["severity_breakdown"][severity] += 1
            else:
                scan_result["severity_breakdown"]["UNKNOWN"] += 1

        # Process passed checks (optional, for completeness)
        passed_checks = checkov_output.get("results", {}).get("passed_checks", [])
        
        for check in passed_checks[:20]:  # Limit to first 20 for brevity
            scan_result["passed_checks"].append({
                "check_id": check.get("check_id"),
                "check_name": check.get("check_name"),
                "resource_type": check.get("resource"),
                "file_path": check.get("file_path", ""),
            })

        return scan_result

    def _count_terraform_files(self, repo_path: Path) -> int:
        """Count .tf files in repository."""
        try:
            tf_files = list(repo_path.rglob("*.tf"))
            # Exclude .terraform directory
            tf_files = [
                f for f in tf_files
                if ".terraform" not in str(f)
            ]
            return len(tf_files)
        except Exception as e:
            logger.error(f"Failed to count .tf files: {e}")
            return 0

    def _display_summary(self, scan_result: Dict):
        """Display scan summary in console."""
        stats = scan_result["statistics"]
        severity = scan_result["severity_breakdown"]

        # Create summary table
        table = Table(title=f"Scan Summary: {scan_result['repository']}")
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="magenta")

        table.add_row("Terraform files", str(scan_result["terraform_files_scanned"]))
        table.add_row("Total checks", str(stats["total_checks"]))
        table.add_row("Passed", f"[green]{stats['passed']}[/green]")
        table.add_row("Failed", f"[red]{stats['failed']}[/red]")
        table.add_row("Pass rate", f"{stats['pass_rate']*100:.1f}%")
        table.add_row("Duration", f"{scan_result['duration_seconds']}s")

        console.print(table)

        # Display severity breakdown if there are violations
        if stats["failed"] > 0:
            console.print("\n[bold]Severity Breakdown:[/bold]")
            
            if severity["CRITICAL"] > 0:
                console.print(f"  [bold red]CRITICAL:[/bold red] {severity['CRITICAL']}")
            if severity["HIGH"] > 0:
                console.print(f"  [red]HIGH:[/red] {severity['HIGH']}")
            if severity["MEDIUM"] > 0:
                console.print(f"  [yellow]MEDIUM:[/yellow] {severity['MEDIUM']}")
            if severity["LOW"] > 0:
                console.print(f"  [blue]LOW:[/blue] {severity['LOW']}")
            if severity["INFO"] > 0:
                console.print(f"  [dim]INFO:[/dim] {severity['INFO']}")

    def scan_multiple_repositories(
        self, repos: List[Dict]
    ) -> List[Dict]:
        """
        Scan multiple repositories.

        Args:
            repos: List of repository metadata with 'local_path' field

        Returns:
            List of scan results
        """
        console.print(
            f"\n[bold blue]Scanning {len(repos)} repositories with Checkov...[/bold blue]"
        )

        scan_results = []

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task(
                "[cyan]Scanning repositories...", total=len(repos)
            )

            for repo in repos:
                if not repo.get("local_path"):
                    logger.warning(f"No local path for {repo['full_name']}")
                    progress.update(task, advance=1)
                    continue

                repo_path = Path(repo["local_path"])
                scan_result = self.scan_repository(
                    repo_path, repo["full_name"]
                )

                if scan_result:
                    # Add repository metadata
                    scan_result["repository_metadata"] = {
                        "name": repo["name"],
                        "full_name": repo["full_name"],
                        "url": repo["url"],
                        "stars": repo["stars"],
                        "size_mb": repo["size_mb"],
                    }
                    scan_results.append(scan_result)

                progress.update(task, advance=1)

        # Display overall summary
        self._display_overall_summary(scan_results)

        return scan_results

    def _display_overall_summary(self, scan_results: List[Dict]):
        """Display overall summary across all scans."""
        if not scan_results:
            console.print("\n[yellow]No scan results to summarize[/yellow]")
            return

        total_repos = len(scan_results)
        total_tf_files = sum(r["terraform_files_scanned"] for r in scan_results)
        total_checks = sum(r["statistics"]["total_checks"] for r in scan_results)
        total_passed = sum(r["statistics"]["passed"] for r in scan_results)
        total_failed = sum(r["statistics"]["failed"] for r in scan_results)
        total_duration = sum(r["duration_seconds"] for r in scan_results)

        # Aggregate severity counts
        severity_totals = defaultdict(int)
        for result in scan_results:
            for severity, count in result["severity_breakdown"].items():
                severity_totals[severity] += count

        console.print("\n" + "="*60)
        console.print("[bold cyan]Overall Scan Summary[/bold cyan]")
        console.print("="*60)

        table = Table()
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")

        table.add_row("Repositories scanned", str(total_repos))
        table.add_row("Terraform files", str(total_tf_files))
        table.add_row("Total checks", str(total_checks))
        table.add_row("Passed", f"[green]{total_passed}[/green]")
        table.add_row("Failed", f"[red]{total_failed}[/red]")
        
        if total_checks > 0:
            pass_rate = (total_passed / total_checks) * 100
            table.add_row("Overall pass rate", f"{pass_rate:.1f}%")
        
        table.add_row("Total duration", f"{total_duration:.1f}s")
        table.add_row("Avg duration/repo", f"{total_duration/total_repos:.1f}s")

        console.print(table)

        console.print("\n[bold]Total Violations by Severity:[/bold]")
        if severity_totals["CRITICAL"] > 0:
            console.print(f"  [bold red]CRITICAL:[/bold red] {severity_totals['CRITICAL']}")
        if severity_totals["HIGH"] > 0:
            console.print(f"  [red]HIGH:[/red] {severity_totals['HIGH']}")
        if severity_totals["MEDIUM"] > 0:
            console.print(f"  [yellow]MEDIUM:[/yellow] {severity_totals['MEDIUM']}")
        if severity_totals["LOW"] > 0:
            console.print(f"  [blue]LOW:[/blue] {severity_totals['LOW']}")

        console.print()

    def get_top_violations(
        self, scan_results: List[Dict], top_n: int = 10
    ) -> List[Dict]:
        """
        Get most common violations across all scans.

        Args:
            scan_results: List of scan results
            top_n: Number of top violations to return

        Returns:
            List of violation summaries
        """
        violation_counts = defaultdict(lambda: {
            "count": 0,
            "check_id": "",
            "check_name": "",
            "severity": "",
            "repos": set(),
        })

        for result in scan_results:
            repo_name = result["repository"]
            
            for violation in result["violations"]:
                check_id = violation["check_id"]
                
                violation_counts[check_id]["count"] += 1
                violation_counts[check_id]["check_id"] = check_id
                violation_counts[check_id]["check_name"] = violation["check_name"]
                violation_counts[check_id]["severity"] = violation["severity"]
                violation_counts[check_id]["repos"].add(repo_name)

        # Sort by count and convert sets to lists
        top_violations = sorted(
            violation_counts.values(),
            key=lambda x: x["count"],
            reverse=True,
        )[:top_n]

        # Convert sets to lists for JSON serialization
        for v in top_violations:
            v["repos"] = list(v["repos"])
            v["repo_count"] = len(v["repos"])

        return top_violations
