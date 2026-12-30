"""Cost model and the hard budget ceiling.

Prices verified 2026-12-30 against the current Anthropic model table. They are
per million tokens, for the standard (non-batch) tier.

The brief names "Haiku 5.5, Sonnet 5.5 and Opus 5.5" for the Phase 7 model-tier
ablation. All three are still served, so the ablation can be run as written.
Note however that Opus 5.6 and Sonnet 5.6 are now the current Opus and Sonnet,
at the same prices as the 5.5 models - so the ablation would compare one current
model (Haiku 5.5) against two superseded ones. See DECISIONS.md D0.12.
"""

from __future__ import annotations

from dataclasses import dataclass

# Hard ceiling from the brief. Treated as a real constraint.
BUDGET_CEILING_USD = 20.00

# The Batch API is billed at 50% of standard rates.
BATCH_DISCOUNT = 0.50

# Prompt caching: cache reads are billed at roughly 0.1x the input rate; cache
# writes at roughly 1.25x. Opus/Sonnet cache-read rates are published directly
# ($0.20 and $0.10 per MTok respectively).
CACHE_READ_MULTIPLIER = 0.10
CACHE_WRITE_MULTIPLIER = 1.25


@dataclass(frozen=True)
class Model:
    model_id: str
    label: str
    input_per_mtok: float
    output_per_mtok: float
    note: str = ""


MODELS: dict[str, Model] = {
    "haiku-5.5": Model(
        "claude-haiku-5-5", "Claude Haiku 5.5", 0.10, 0.50,
        "Prices apply up to 100K-token prompts; $0.50/$2.50 beyond.",
    ),
    "sonnet-5.5": Model(
        "claude-sonnet-5-5", "Claude Sonnet 5.5", 2.00, 10.00,
        "Named in the brief; superseded by Sonnet 5.6 at the same price.",
    ),
    "sonnet-5.6": Model(
        "claude-sonnet-5-6", "Claude Sonnet 5.6", 2.00, 10.00,
        "Current Sonnet.",
    ),
    "opus-5.5": Model(
        "claude-opus-5-5", "Claude Opus 5.5", 4.00, 20.00,
        "Named in the brief; superseded by Opus 5.6 at the same price.",
    ),
    "opus-5.6": Model(
        "claude-opus-5-6", "Claude Opus 5.6", 4.00, 20.00,
        "Current Opus.",
    ),
}


def estimate(
    model_key: str,
    n_documents: int,
    input_tokens_per_doc: int,
    output_tokens_per_doc: int,
    batch: bool = True,
    cached_prefix_tokens: int = 0,
) -> dict:
    """Estimate the cost of one extraction run.

    cached_prefix_tokens is the size of the instruction block held in the prompt
    cache; it is billed once at the write rate and then at the read rate per
    document, rather than at the full input rate every time.
    """
    m = MODELS[model_key]
    mult = BATCH_DISCOUNT if batch else 1.0

    variable_in = max(0, input_tokens_per_doc - cached_prefix_tokens)
    in_tok = variable_in * n_documents
    out_tok = output_tokens_per_doc * n_documents

    cost_in = in_tok / 1e6 * m.input_per_mtok * mult
    cost_out = out_tok / 1e6 * m.output_per_mtok * mult

    cost_cache = 0.0
    if cached_prefix_tokens:
        write = cached_prefix_tokens / 1e6 * m.input_per_mtok \
            * CACHE_WRITE_MULTIPLIER * mult
        read = cached_prefix_tokens * n_documents / 1e6 * m.input_per_mtok \
            * CACHE_READ_MULTIPLIER * mult
        cost_cache = write + read

    total = cost_in + cost_out + cost_cache
    return {
        "model": m.model_id,
        "label": m.label,
        "documents": n_documents,
        "batch": batch,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cost_input_usd": round(cost_in, 4),
        "cost_output_usd": round(cost_out, 4),
        "cost_cache_usd": round(cost_cache, 4),
        "total_usd": round(total, 4),
        "pct_of_ceiling": round(100 * total / BUDGET_CEILING_USD, 1),
    }
