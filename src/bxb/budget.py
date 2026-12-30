"""Cost model and the hard budget ceiling.

Prices per million tokens, standard (non-batch) tier. Anthropic prices verified
2026-12-30 against the current model table; OpenAI and Google prices verified the
same day against their live pricing pages.

The model set is deliberately arranged as a 2x2 of price tier against provider,
not as a leaderboard. OpenAI's tiers price-match Anthropic's almost exactly, so
holding price constant isolates the thing the project now asks about - whether
automated extraction is economically viable - from vendor identity.

    ~$0.10 / $0.50 per MTok   Claude Haiku 5.5   vs   gpt-6-luna
    ~$2.00 / $10.00 per MTok  Claude Sonnet 5.6  vs   gpt-6.2-sol
    ~$4.00 / $20.00 per MTok  Claude Opus 5.6    vs   gemini-4-carbon

Google's Gemini is costed but not recommended as the second provider: its Flash
prices double on 2027-01-01 (gemini-3.8-flash goes from $0.75/$3.75 to
$1.50/$7.50), and its Batch mode is unavailable on the free tier, so it is both
less stable to budget against and no cheaper to start with.
"""

from __future__ import annotations

from dataclasses import dataclass

# Hard ceiling from the brief. Treated as a real constraint.
BUDGET_CEILING_USD = 20.00

# Batch APIs are billed at 50% of standard rates. Verified for Anthropic,
# OpenAI ("50% cost discount compared to synchronous APIs", 24h window) and
# Gemini ("at 50% of the standard cost", 24h target).
BATCH_DISCOUNT = 0.50

CACHE_WRITE_MULTIPLIER = 1.25


@dataclass(frozen=True)
class Model:
    model_id: str
    label: str
    provider: str
    tier: str
    input_per_mtok: float
    output_per_mtok: float
    cached_input_per_mtok: float
    note: str = ""


MODELS: dict[str, Model] = {
    # --- Anthropic ------------------------------------------------------
    "haiku-5.5": Model(
        "claude-haiku-5-5", "Claude Haiku 5.5", "anthropic", "low",
        0.10, 0.50, 0.01,
        "Prices apply to prompts up to 100K tokens; $0.50/$2.50 beyond. "
        "Patents at ~75K tokens stay inside the cheaper band.",
    ),
    "sonnet-5.6": Model(
        "claude-sonnet-5-6", "Claude Sonnet 5.6", "anthropic", "mid",
        2.00, 10.00, 0.10, "Current Sonnet.",
    ),
    "opus-5.6": Model(
        "claude-opus-5-6", "Claude Opus 5.6", "anthropic", "high",
        4.00, 20.00, 0.20, "Current Opus.",
    ),
    # --- OpenAI ---------------------------------------------------------
    "gpt-6-luna": Model(
        "gpt-6-luna", "GPT-6 Luna", "openai", "low",
        0.10, 0.50, 0.01,
        "Price-matches Haiku 5.5 exactly. Long-context rates ($0.20/$0.75) "
        "apply above 272K input tokens, which this workload stays under.",
    ),
    "gpt-6.2-sol": Model(
        "gpt-6.2-sol", "GPT-6.2 Sol", "openai", "mid",
        2.00, 10.00, 0.10, "Price-matches Sonnet 5.6 exactly.",
    ),
    # --- Google ---------------------------------------------------------
    "gemini-3.8-flash": Model(
        "gemini-3.8-flash", "Gemini 3.8 Flash", "google", "low-mid",
        0.75, 3.75, 0.075,
        "WARNING: rises to $1.50/$7.50 on 2027-01-01. Batch unavailable on "
        "the free tier.",
    ),
    "gemini-4-carbon": Model(
        "gemini-4-carbon", "Gemini 4 Carbon", "google", "high",
        4.00, 20.00, 0.20, "Price-matches Opus 5.6. Not on the free tier.",
    ),
}

PROVIDER_CREDENTIAL = {
    "anthropic": "ANTHROPIC_API_KEY (or `ant auth login`)",
    "openai": "OPENAI_API_KEY, from platform.openai.com; $5 of credit needed "
              "to reach the Build usage tier",
    "google": "GEMINI_API_KEY, from aistudio.google.com/api-keys; billing must "
              "be enabled before Batch mode can be used",
}


def estimate(
    model_key: str,
    input_tokens: int,
    output_tokens: int,
    n_requests: int = 1,
    batch: bool = True,
    cached_prefix_tokens: int = 0,
) -> dict:
    """Cost of a run, given already-summed input and output token counts.

    `cached_prefix_tokens` is the instruction block held in the prompt cache:
    billed once at the write rate, then at the cached rate per request, instead
    of at the full input rate every time. Those tokens must NOT also be counted
    in `input_tokens`.
    """
    m = MODELS[model_key]
    mult = BATCH_DISCOUNT if batch else 1.0

    cost_in = input_tokens / 1e6 * m.input_per_mtok * mult
    cost_out = output_tokens / 1e6 * m.output_per_mtok * mult

    cost_cache = 0.0
    if cached_prefix_tokens:
        write = (cached_prefix_tokens / 1e6 * m.input_per_mtok
                 * CACHE_WRITE_MULTIPLIER * mult)
        read = (cached_prefix_tokens * n_requests / 1e6
                * m.cached_input_per_mtok * mult)
        cost_cache = write + read

    total = cost_in + cost_out + cost_cache
    return {
        "model": m.model_id,
        "label": m.label,
        "provider": m.provider,
        "requests": n_requests,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_input_usd": round(cost_in, 4),
        "cost_output_usd": round(cost_out, 4),
        "cost_cache_usd": round(cost_cache, 4),
        "total_usd": round(total, 4),
        "pct_of_ceiling": round(100 * total / BUDGET_CEILING_USD, 1),
    }
