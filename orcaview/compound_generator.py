"""
compound_generator.py
---------------------
Assembles ORCA Compound scripting language blocks from a list of
CompoundStep data objects. The generated text is embedded inside a
%Compound … EndRun block as part of the full ORCA input file.

ORCA Compound Manual Reference: §8.2 Compound (ORCA 6.1)
"""

from dataclasses import dataclass, field


@dataclass
class CompoundStep:
    """Data model for one New_Step … Step_End block in a Compound workflow."""
    label: str = "Step"
    job_type: str = "SP"          # SP, Opt, Freq, OptTS, IRC, NEB, GOAT
    method_line: str = ""         # Full keyword string, e.g. "B3LYP D3BJ def2-SVP"
    geometry_mode: str = "previous"  # "previous", "step_N", "inline", "file"
    geometry_ref: int = 0         # Step number if geometry_mode == "step_N"
    geometry_xyz: str = ""        # Raw atom lines if geometry_mode == "inline"
    geometry_file: str = ""       # Filepath if geometry_mode == "file"
    charge: int = 0
    multiplicity: int = 1
    extra_blocks: str = ""        # Additional %block ... end text
    note: str = ""                # Comment placed above the step


class CompoundGenerator:
    """Generates a full ORCA Compound script from a list of CompoundSteps."""

    def __init__(self):
        self.steps: list[CompoundStep] = []
        self.variables: dict[str, str] = {}  # name -> value (as string)
        self.nprocs: int = 1
        self.memory_mb: int = 4000

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_steps(self, steps: list[CompoundStep]):
        self.steps = steps

    def set_variables(self, variables: dict[str, str]):
        self.variables = variables

    def set_resources(self, nprocs: int, memory_mb: int):
        self.nprocs = nprocs
        self.memory_mb = memory_mb

    def generate_full_input(self) -> str:
        """Returns the complete ORCA input file text including resource blocks."""
        parts = []

        # Resource declarations — must be at the top level, NOT inside steps
        parts.append(f"%pal\n    nprocs {self.nprocs}\nend")
        parts.append(f"%maxcore {self.memory_mb}")

        # The compound block
        parts.append(self._generate_compound_block())

        return "\n\n".join(parts)

    def generate_compound_block_only(self) -> str:
        """Returns only the %Compound … EndRun block (for preview)."""
        return self._generate_compound_block()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_compound_block(self) -> str:
        lines = ["%Compound"]

        # User-defined variables
        if self.variables:
            lines.append("  # --- User variables ---")
            for name, value in self.variables.items():
                # Quote strings, leave numbers bare
                try:
                    float(value)
                    lines.append(f"  Variable {name} = {value};")
                except ValueError:
                    if value.lower() in ("true", "false"):
                        lines.append(f"  Variable {name} = {value};")
                    else:
                        lines.append(f'  Variable {name} = "{value}";')
            lines.append("")

        # Steps
        for i, step in enumerate(self.steps, start=1):
            step_lines = self._generate_step(i, step)
            lines.extend(step_lines)
            lines.append("")

        lines.append("EndRun")
        return "\n".join(lines)

    def _generate_step(self, step_num: int, step: CompoundStep) -> list[str]:
        lines = []

        # Comment header
        if step.note:
            lines.append(f"  # Step {step_num}: {step.note}")
        else:
            lines.append(f"  # Step {step_num}: {step.label}")

        # Geometry pre-read if needed
        if step.geometry_mode == "step_N" and step.geometry_ref > 0:
            lines.append(f"  Read_Geom({step.geometry_ref});")

        lines.append("  New_Step")

        # Keyword line
        if step.method_line:
            lines.append(f"    ! {step.job_type} {step.method_line}")
        else:
            lines.append(f"    ! {step.job_type}")

        # Extra blocks (e.g. %geom, %scf)
        if step.extra_blocks.strip():
            for block_line in step.extra_blocks.strip().splitlines():
                lines.append(f"    {block_line}")

        # Geometry block
        if step.geometry_mode == "inline" and step.geometry_xyz.strip():
            lines.append(f"    * xyz {step.charge} {step.multiplicity}")
            for coord_line in step.geometry_xyz.strip().splitlines():
                lines.append(f"      {coord_line.strip()}")
            lines.append("    *")
        elif step.geometry_mode == "file" and step.geometry_file.strip():
            lines.append(f"    * xyzfile {step.charge} {step.multiplicity} {step.geometry_file}")
        # "previous" and "step_N" modes: no geometry block needed
        # (ORCA Compound automatically inherits from the previous step,
        #  or Read_Geom was already written above for step_N mode)

        lines.append("  Step_End")
        return lines
