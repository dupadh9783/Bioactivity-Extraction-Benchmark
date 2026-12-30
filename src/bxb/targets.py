"""Candidate targets for Phase 0.

Targets are identified by UniProt accession, not by ChEMBL target ID or by
name, because the accession is the only identifier that both ChEMBL and
BindingDB carry and that is stable across releases. ChEMBL target IDs are
resolved from the accession at query time and the resolved pref_name is printed
so the mapping can be checked by eye.

The six named candidates come from the project brief. Two further targets are
included purely as calibration, so that the brief's author can see what a
data-rich target looks like next to a sparse one:

  - EGFR, the canonical data-rich kinase: very large literature, but measured by
    a mixture of biochemical kinase assays and cell proliferation assays, so it
    illustrates the assay-homogeneity problem.
  - Carbonic anhydrase II, a data-rich enzyme measured almost entirely by a
    single stopped-flow CO2 hydration readout, so it illustrates what good assay
    homogeneity looks like.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    key: str
    gene: str
    label: str
    uniprot: str
    role: str  # "candidate" (from the brief) or "calibration"
    note: str = ""


TARGETS: tuple[Target, ...] = (
    Target("hpse", "HPSE", "Heparanase", "Q9Y251", "candidate",
           "The brief's lead candidate."),
    Target("cyp3a4", "CYP3A4", "Cytochrome P450 3A4", "P08684", "candidate",
           "ADME target; inhibition data largely from DDI studies."),
    Target("cyp2d6", "CYP2D6", "Cytochrome P450 2D6", "P10635", "candidate"),
    Target("cyp2c9", "CYP2C9", "Cytochrome P450 2C9", "P11712", "candidate"),
    Target("alk", "ALK", "ALK tyrosine kinase receptor", "Q9UM73", "candidate",
           "Oncology kinase; mixed biochemical and cell-based readouts."),
    Target("egfr", "EGFR", "Epidermal growth factor receptor", "P00533",
           "calibration", "Data-rich kinase, heterogeneous assays."),
    Target("ca2", "CA2", "Carbonic anhydrase II", "P00918", "calibration",
           "Data-rich enzyme, homogeneous single readout."),
    Target("ache", "ACHE", "Acetylcholinesterase", "P22303", "calibration",
           "Data-rich enzyme, homogeneous Ellman readout; third calibration "
           "target, reported but not one of the two headline calibrators."),
)

BY_KEY = {t.key: t for t in TARGETS}
BY_UNIPROT = {t.uniprot: t for t in TARGETS}
ACCESSIONS = tuple(t.uniprot for t in TARGETS)
