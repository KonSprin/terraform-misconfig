"""
Comparison Visualizer
====================

Generates simple charts for Checkov vs ML comparison.
"""

import logging
from pathlib import Path
from typing import Dict, List
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

from rich.console import Console

logger = logging.getLogger(__name__)
console = Console()


class ComparisonVisualizer:
    """Generate visualization charts for comparison results."""

    def __init__(self, output_dir: str = "data/charts"):
        """
        Initialize visualizer.

        Args:
            output_dir: Directory to save charts
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (10, 6)

    def plot_agreement_breakdown(self, comparison: Dict) -> Path:
        """
        Plot agreement breakdown as bar chart.

        Args:
            comparison: Comparison results

        Returns:
            Path to saved chart
        """
        try:
            agreement = comparison["agreement"]
            
            # Data
            categories = ["Both\nflagged", "Checkov\nonly", "ML\nonly", "Neither\nflagged"]
            values = [
                agreement["both_flagged"],
                agreement["checkov_only"],
                agreement["ml_only"],
                agreement["neither_flagged"]
            ]
            colors = ['#ffd700', '#4169e1', '#32cd32', '#d3d3d3']
            
            # Create plot
            fig, ax = plt.subplots()
            bars = ax.bar(categories, values, color=colors, alpha=0.7, edgecolor='black')
            
            # Add value labels
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}',
                       ha='center', va='bottom', fontweight='bold')
            
            ax.set_ylabel('Liczba zasobów', fontsize=12)
            ax.set_title('Porównanie wykryć: Checkov vs ML', fontsize=14, fontweight='bold')
            ax.set_ylim(0, max(values) * 1.2)
            
            # Save
            output_path = self.output_dir / "agreement_breakdown.png"
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            console.print(f"[green]✓[/green] Chart saved: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate agreement chart: {e}")
            return None

    def plot_severity_comparison(self, comparison: Dict) -> Path:
        """
        Plot severity comparison as grouped bar chart.

        Args:
            comparison: Comparison results

        Returns:
            Path to saved chart
        """
        try:
            severity = comparison["severity_comparison"]
            
            # Data
            checkov_vals = [
                severity["checkov"]["critical"] + severity["checkov"]["high"],
                severity["checkov"]["medium"],
                severity["checkov"]["low"]
            ]
            ml_vals = [
                severity["ml"]["high"],
                severity["ml"]["medium"],
                severity["ml"]["low"]
            ]
            
            x = ['Wysoka/Krytyczna', 'Średnia', 'Niska']
            x_pos = range(len(x))
            width = 0.35
            
            # Create plot
            fig, ax = plt.subplots()
            ax.bar([p - width/2 for p in x_pos], checkov_vals, width, 
                  label='Checkov', color='#4169e1', alpha=0.8)
            ax.bar([p + width/2 for p in x_pos], ml_vals, width,
                  label='ML', color='#32cd32', alpha=0.8)
            
            ax.set_ylabel('Liczba naruszeń', fontsize=12)
            ax.set_title('Porównanie wagi naruszeń', fontsize=14, fontweight='bold')
            ax.set_xticks(x_pos)
            ax.set_xticklabels(x)
            ax.legend()
            ax.set_ylim(0, max(max(checkov_vals), max(ml_vals)) * 1.2)
            
            # Save
            output_path = self.output_dir / "severity_comparison.png"
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            console.print(f"[green]✓[/green] Chart saved: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate severity chart: {e}")
            return None

    def plot_speed_comparison(self, comparison: Dict) -> Path:
        """
        Plot speed comparison as horizontal bar chart.

        Args:
            comparison: Comparison results

        Returns:
            Path to saved chart
        """
        try:
            speed = comparison["speed"]
            
            # Data
            tools = ['Checkov', 'ML']
            times = [speed["checkov_seconds"], speed["ml_seconds"]]
            colors = ['#4169e1', '#32cd32']
            
            # Create plot
            fig, ax = plt.subplots()
            bars = ax.barh(tools, times, color=colors, alpha=0.7, edgecolor='black')
            
            # Add value labels
            for i, (bar, time) in enumerate(zip(bars, times)):
                ax.text(time, i, f'  {time:.1f}s', 
                       va='center', fontweight='bold')
            
            ax.set_xlabel('Czas skanowania (sekundy)', fontsize=12)
            ax.set_title(f'Porównanie szybkości (przyspieszenie: {speed["speedup_factor"]:.1f}x)', 
                        fontsize=14, fontweight='bold')
            ax.set_xlim(0, max(times) * 1.3)
            
            # Save
            output_path = self.output_dir / "speed_comparison.png"
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            console.print(f"[green]✓[/green] Chart saved: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate speed chart: {e}")
            return None

    def generate_all_charts(self, comparison: Dict) -> Dict[str, Path]:
        """
        Generate all comparison charts.

        Args:
            comparison: Comparison results

        Returns:
            Dictionary of chart_name -> path
        """
        console.print("\n[bold blue]Generating comparison charts...[/bold blue]")
        
        charts = {}
        
        charts["agreement"] = self.plot_agreement_breakdown(comparison)
        charts["severity"] = self.plot_severity_comparison(comparison)
        charts["speed"] = self.plot_speed_comparison(comparison)
        
        console.print("[green]✓[/green] All charts generated")
        
        return charts
