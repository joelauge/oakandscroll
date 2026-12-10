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


# Purpose-built builders, selected with params.builder (they win over the archetype default).
# name -> (module, function)
BUILDERS = {}


def register(name, module, func):
    BUILDERS[name] = (module, func)


def _load_builders():
    from archetypes import registry  # noqa: F401  (populates BUILDERS)


def build_workbook(spec, anchor=None, edition=None):
    """Build an openpyxl workbook for a catalog spec. Unknown archetypes fall back to tracker."""
    _load_builders()
    arch = resolve(spec.get("archetype")) or "tracker"
    params = spec.get("params") if isinstance(spec.get("params"), dict) else {}
    book = Book(spec, anchor=anchor, edition=edition)
    b = str(params.get("builder") or "")
    if b in BUILDERS:
        mod, fn = BUILDERS[b]
        getattr(importlib.import_module(f"archetypes.{mod}"), fn)(book)
        return book, arch
    mod = importlib.import_module(f"archetypes.{arch}")
    mod.build(book)
    return book, arch
