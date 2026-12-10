"""Archetype registry. Each builder takes a kit.Book (spec already parsed) and fills it."""
import importlib

from kit import Book

ARCHETYPES = ["budget", "tracker", "debt", "savings_goal", "net_worth", "calculator",
              "event_budget", "investment", "business_side", "planner"]

ALIASES = {
    "savings": "savings_goal", "savings_goals": "savings_goal", "goal": "savings_goal",
    "goals": "savings_goal", "networth": "net_worth", "net-worth": "net_worth",
    "event": "event_budget", "events": "event_budget", "investments": "investment",
    "portfolio": "investment", "business": "business_side", "side_hustle": "business_side",
    "calculators": "calculator", "debt_payoff": "debt", "budgets": "budget", "plan": "planner",
}


def resolve(archetype):
    a = str(archetype or "").strip().lower().replace("-", "_").replace(" ", "_")
    a = ALIASES.get(a, a)
    return a if a in ARCHETYPES else None


def build_workbook(spec, anchor=None):
    """Build an openpyxl workbook for a catalog spec. Unknown archetypes fall back to tracker."""
    arch = resolve(spec.get("archetype")) or "tracker"
    mod = importlib.import_module(f"archetypes.{arch}")
    book = Book(spec, anchor=anchor)
    mod.build(book)
    return book, arch
