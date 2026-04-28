from pathlib import Path


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark")


REPLACEMENTS = [
    (
        "pre-equilibration 1ps",
        "pre-equilibration 100ps with timestep 1e-3",
    ),
    (
        "1ps of pre-equilibration",
        "100ps of pre-equilibration with timestep 1e-3",
    ),
    (
        "analyze potential energy and temperature of the pre-equilibration phase to judge if equilibrated, and generate a new simulation plan including production simulation.",
        "analyze potential energy and temperature of the pre-equilibration phase to judge if equilibrated, then estimate the required production simulation time and generate a new simulation plan including production simulation. Due to resource limits, the planned production simulation time should not exceed 10ns.",
    ),
    (
        "Estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and generate a new simulation plan including production simulation  based on your inferred duration.",
        "Then estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and generate a new simulation plan including production simulation based on your inferred duration. Due to resource limits, the planned production simulation time should not exceed 10ns.",
    ),
    (
        "Estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and generate a new simulation plan including production simulation based on your inferred duration.",
        "Then estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and generate a new simulation plan including production simulation based on your inferred duration. Due to resource limits, the planned production simulation time should not exceed 10ns.",
    ),
    (
        "Estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and perform a new production simulation based on your inferred duration.",
        "Then estimate how long production simulation is needed to reach equilibrium based on the RMSD of the equilibration phase, and perform a new production simulation based on your inferred duration. Due to resource limits, the planned production simulation time should not exceed 10ns.",
    ),
]


def should_update(text: str) -> bool:
    has_pre_eq = "pre-equilibration 1ps" in text or "1ps of pre-equilibration" in text
    has_iterative_plan = (
        "generate a new simulation plan including production simulation" in text
        or "production simulation based on your inferred duration" in text
    )
    return has_pre_eq and has_iterative_plan


def main() -> None:
    changed = []
    for path in sorted(ROOT.glob("L[0-6]/**/prompts.py")):
        text = path.read_text()
        if not should_update(text):
            continue
        new_text = text
        for old, new in REPLACEMENTS:
            new_text = new_text.replace(old, new)
        if new_text != text:
            path.write_text(new_text)
            changed.append(path)

    for path in changed:
        print(path)
    print(f"TOTAL_CHANGED={len(changed)}")


if __name__ == "__main__":
    main()
