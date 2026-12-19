"""Run just the unrestricted half of the synthetic comparison."""

from scripts.evaluate_comparison import evaluate, summarize, write_results


if __name__ == "__main__":
    rows = evaluate("baseline")
    summarize(rows)
    write_results("baseline_results.csv", rows)
