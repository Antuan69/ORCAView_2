"""
compound_tab.py
---------------
The Compound Workflow tab for ORCAView.

Provides a structured builder for ORCA Compound scripts with:
  - Step list (ordered list of New_Step…Step_End blocks)
  - Per-step editor (method line, job type, geometry source, extra blocks)
  - Variable table
  - Preset templates
  - Live script preview with copy/save
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel, QPushButton,
    QComboBox, QListWidget, QListWidgetItem, QTextEdit, QLineEdit,
    QFormLayout, QGroupBox, QSpinBox, QTabWidget, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QFrame, QStackedWidget
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from .. import config
from ..compound_generator import CompoundGenerator, CompoundStep


class CompoundTab(QWidget):
    """Multi-step Compound workflow builder."""

    # Emitted when the compound script is ready to be submitted
    compound_ready = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._steps: list[CompoundStep] = []
        self._generator = CompoundGenerator()
        self._build_ui()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)

        # Top toolbar
        toolbar = self._build_toolbar()
        main_layout.addLayout(toolbar)

        # Main splitter: step panel | editor | preview
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter, stretch=1)

        # Left: step list
        left_panel = self._build_step_list_panel()
        splitter.addWidget(left_panel)

        # Center: editor tabs (Step Editor + Variables)
        center_panel = self._build_editor_panel()
        splitter.addWidget(center_panel)

        # Right: live preview
        right_panel = self._build_preview_panel()
        splitter.addWidget(right_panel)

        splitter.setSizes([220, 360, 320])

    def _build_toolbar(self) -> QHBoxLayout:
        layout = QHBoxLayout()

        # Preset loader
        preset_label = QLabel("Preset:")
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(list(config.COMPOUND_PRESETS.keys()))
        load_btn = QPushButton("Load Preset")
        load_btn.clicked.connect(lambda: self._load_preset())

        layout.addWidget(preset_label)
        layout.addWidget(self.preset_combo)
        layout.addWidget(load_btn)
        layout.addStretch()

        # Generate button
        gen_btn = QPushButton("⚡ Generate Full Input")
        gen_btn.setToolTip("Assemble the complete ORCA input file with %pal, %maxcore and %Compound block")
        gen_btn.clicked.connect(self._generate_and_emit)
        layout.addWidget(gen_btn)

        return layout

    def _build_step_list_panel(self) -> QWidget:
        panel = QGroupBox("Workflow Steps")
        v = QVBoxLayout(panel)

        # Add / remove / reorder buttons
        btn_row = QHBoxLayout()
        add_btn = QPushButton("+ Add Step")
        add_btn.clicked.connect(lambda: self._add_step())
        dup_btn = QPushButton("⎘ Duplicate")
        dup_btn.clicked.connect(lambda: self._duplicate_step())
        up_btn = QPushButton("▲")
        up_btn.setFixedWidth(30)
        up_btn.clicked.connect(lambda: self._move_step_up())
        dn_btn = QPushButton("▼")
        dn_btn.setFixedWidth(30)
        dn_btn.clicked.connect(lambda: self._move_step_down())
        del_btn = QPushButton("× Remove")
        del_btn.clicked.connect(lambda: self._remove_step())
        btn_row.addWidget(add_btn)
        btn_row.addWidget(dup_btn)
        btn_row.addWidget(up_btn)
        btn_row.addWidget(dn_btn)
        btn_row.addWidget(del_btn)
        v.addLayout(btn_row)

        self.step_list = QListWidget()
        self.step_list.setAlternatingRowColors(True)
        self.step_list.currentRowChanged.connect(self._on_step_selected)
        v.addWidget(self.step_list)

        return panel

    def _build_editor_panel(self) -> QWidget:
        tabs = QTabWidget()

        # --- Step Editor tab ---
        step_editor = QWidget()
        form = QFormLayout(step_editor)

        self.step_label_edit = QLineEdit()
        self.step_label_edit.setPlaceholderText("e.g. Geometry Optimization")
        form.addRow("Step Label:", self.step_label_edit)

        self.step_job_type_combo = QComboBox()
        self.step_job_type_combo.addItems(["SP", "Opt", "Freq", "OptTS", "IRC", "NEB", "GOAT"])
        form.addRow("Job Type:", self.step_job_type_combo)

        # ------------------------------------------------------------------
        # Method Builder  (collapsible panel)
        # ------------------------------------------------------------------
        builder_box = QGroupBox("Method Builder")
        builder_box.setCheckable(True)
        builder_box.setChecked(True)
        builder_v = QVBoxLayout(builder_box)
        builder_form = QFormLayout()
        builder_v.addLayout(builder_form)

        # Method type
        self.mb_method_combo = QComboBox()
        self.mb_method_combo.addItems(["DFT", "HF", "Semi-Empirical", "xTB", "Composite (3c)"])
        self.mb_method_combo.currentTextChanged.connect(self._on_mb_method_changed)
        builder_form.addRow("Method Type:", self.mb_method_combo)

        # Stacked: DFT functional / HF variant / SE / xTB / composite
        self.mb_stack = QStackedWidget()

        # DFT functional
        self.mb_dft_func_combo = QComboBox()
        _dft_grouped = {
            "Local": ["HFS", "LDA", "VWN", "VWN5", "PWLDA"],
            "GGA / meta-GGA": ["BP86", "BLYP", "OLYP", "PBE", "RPBE", "REVPBE",
                               "B97M-V", "B97M-D3BJ", "TPSS", "REVTPSS",
                               "SCANFUNC", "RSCAN", "R2SCAN"],
            "Hybrid": ["B3LYP", "B3P86", "B3PW91", "PBE0", "REVPBE0",
                       "BHANDHLYP", "M06", "M062X", "PW6B95", "TPSSH",
                       "R2SCANH", "R2SCAN0", "R2SCAN50", "X3LYP"],
            "Double-Hybrid": ["B2PLYP", "MPW2PLYP", "B2GP-PLYP",
                              "DSD-BLYP D3BJ", "DSD-PBEP86 D3BJ",
                              "PWPB95", "PBE-QIDH"],
        }
        for grp, items in _dft_grouped.items():
            self.mb_dft_func_combo.addItem(f"-- {grp} --")
            idx = self.mb_dft_func_combo.count() - 1
            self.mb_dft_func_combo.model().item(idx).setEnabled(False)
            self.mb_dft_func_combo.addItems(items)
        # Default to B3LYP
        self.mb_dft_func_combo.setCurrentText("B3LYP")
        self.mb_stack.addWidget(self.mb_dft_func_combo)   # index 0 = DFT

        # HF variant
        self.mb_hf_combo = QComboBox()
        self.mb_hf_combo.addItems(["RHF", "UHF", "ROHF", "CASSCF", "ROKS"])
        self.mb_stack.addWidget(self.mb_hf_combo)          # index 1 = HF

        # Semi-Empirical
        self.mb_se_combo = QComboBox()
        self.mb_se_combo.addItems(["AM1", "PM3", "MNDO", "CNDO", "INDO", "ZINDO", "NDDO"])
        self.mb_stack.addWidget(self.mb_se_combo)          # index 2 = SE

        # xTB
        self.mb_xtb_combo = QComboBox()
        self.mb_xtb_combo.addItems(["GFN0-xTB", "GFN1-xTB", "GFN2-xTB", "GFN-FF"])
        self.mb_stack.addWidget(self.mb_xtb_combo)         # index 3 = xTB

        # Composite (3c)
        self.mb_composite_combo = QComboBox()
        self.mb_composite_combo.addItems(config.COMPOSITE_METHODS)
        self.mb_stack.addWidget(self.mb_composite_combo)   # index 4 = 3c

        builder_form.addRow("Functional / Method:", self.mb_stack)

        # Basis set (hidden for composite and SE/xTB)
        self.mb_basis_combo = QComboBox()
        _basis_grouped = {
            "Karlsruhe def2": [
                "def2-SVP", "def2-SV(P)", "def2-TZVP", "def2-TZVPP",
                "def2-QZVP", "def2-QZVPP",
                "def2-SVPD", "def2-TZVPD", "def2-TZVPPD",
                "ma-def2-SVP", "ma-def2-TZVP", "ma-def2-TZVPP",
            ],
            "Pople": [
                "STO-3G", "3-21G", "6-31G", "6-31G*", "6-31G**",
                "6-31+G*", "6-31+G**", "6-31++G**",
                "6-311G", "6-311G*", "6-311G**",
                "6-311+G*", "6-311+G**", "6-311++G**",
            ],
            "Dunning cc": [
                "cc-pVDZ", "cc-pVTZ", "cc-pVQZ",
                "aug-cc-pVDZ", "aug-cc-pVTZ", "aug-cc-pVQZ",
                "cc-pwCVDZ", "cc-pwCVTZ", "cc-pwCVQZ",
            ],
            "Ahlrichs": [
                "SV", "SV(P)", "SVP", "TZVP", "TZVPP", "QZVP", "QZVPP",
            ],
        }
        for grp, items in _basis_grouped.items():
            self.mb_basis_combo.addItem(f"-- {grp} --")
            idx = self.mb_basis_combo.count() - 1
            self.mb_basis_combo.model().item(idx).setEnabled(False)
            self.mb_basis_combo.addItems(items)
        self.mb_basis_combo.setCurrentText("def2-SVP")
        builder_form.addRow("Basis Set:", self.mb_basis_combo)
        self.mb_basis_row_label = builder_form.labelForField(self.mb_basis_combo)

        # Dispersion
        self.mb_dispersion_combo = QComboBox()
        self.mb_dispersion_combo.addItems([
            "None", "D2", "D3", "D3BJ", "D3ZERO", "D4", "VV10", "NOVDW"
        ])
        builder_form.addRow("Dispersion:", self.mb_dispersion_combo)

        # gCP
        self.mb_gcp_combo = QComboBox()
        self.mb_gcp_combo.addItems(["None"] + config.GCP_DFT_LEVELS[1:])
        builder_form.addRow("gCP (BSSE):", self.mb_gcp_combo)
        self.mb_gcp_label = builder_form.labelForField(self.mb_gcp_combo)
        # Update gCP list when method type changes
        self.mb_method_combo.currentTextChanged.connect(self._update_mb_gcp_options)

        # Solvation
        self.mb_solv_model_combo = QComboBox()
        self.mb_solv_model_combo.addItems([
            "None", "CPCM", "SMD", "COSMO"
        ])
        builder_form.addRow("Solvation:", self.mb_solv_model_combo)

        self.mb_solvent_combo = QComboBox()
        _solvents = [
            "water", "acetonitrile", "methanol", "ethanol", "dmso",
            "thf", "chloroform", "dichloromethane", "toluene", "hexane",
            "benzene", "acetone", "dmf", "diethylether", "pyridine",
        ]
        self.mb_solvent_combo.addItems(_solvents)
        builder_form.addRow("Solvent:", self.mb_solvent_combo)
        self.mb_solv_model_combo.currentTextChanged.connect(
            lambda v: self.mb_solvent_combo.setEnabled(v != "None")
        )
        self.mb_solvent_combo.setEnabled(False)  # disabled until solvation chosen

        # Build button
        build_btn = QPushButton("\u25b6  Build Keyword Line")
        build_btn.setToolTip("Assemble the keyword line from all selected options and insert it into the Keywords field below")
        build_btn.clicked.connect(lambda: self._build_keyword_from_builder())
        builder_v.addWidget(build_btn)

        form.addRow(builder_box)

        # Keywords (manual override / result of builder)
        self.step_method_edit = QLineEdit()
        self.step_method_edit.setPlaceholderText("e.g. B3LYP D3BJ def2-SVP  or  r2SCAN-3c  — use Method Builder above or type directly")
        form.addRow("Keywords:", self.step_method_edit)

        # Geometry source
        geo_box = QGroupBox("Geometry Source")
        geo_v = QVBoxLayout(geo_box)
        self.geo_mode_combo = QComboBox()
        self.geo_mode_combo.addItems([
            "From previous step (implicit)",
            "From step N (Read_Geom)",
            "Custom XYZ (inline)",
            "From file (xyzfile)",
        ])
        self.geo_mode_combo.currentIndexChanged.connect(self._on_geo_mode_changed)
        geo_v.addWidget(self.geo_mode_combo)

        # Step N spinner (hidden unless mode == step_N)
        self.geo_stepn_widget = QWidget()
        sn_row = QHBoxLayout(self.geo_stepn_widget)
        sn_row.setContentsMargins(0, 0, 0, 0)
        sn_row.addWidget(QLabel("Read geometry from step:"))
        self.geo_stepn_spin = QSpinBox()
        self.geo_stepn_spin.setMinimum(1)
        self.geo_stepn_spin.setMaximum(99)
        sn_row.addWidget(self.geo_stepn_spin)
        sn_row.addStretch()
        geo_v.addWidget(self.geo_stepn_widget)
        self.geo_stepn_widget.setVisible(False)

        # Inline XYZ editor (hidden unless mode == inline)
        self.geo_xyz_widget = QWidget()
        xyz_v = QVBoxLayout(self.geo_xyz_widget)
        xyz_v.setContentsMargins(0, 0, 0, 0)
        xyz_v.addWidget(QLabel("Charge:"))
        self.geo_charge_spin = QSpinBox()
        self.geo_charge_spin.setRange(-10, 10)
        xyz_v.addWidget(self.geo_charge_spin)
        xyz_v.addWidget(QLabel("Multiplicity:"))
        self.geo_mult_spin = QSpinBox()
        self.geo_mult_spin.setRange(1, 10)
        xyz_v.addWidget(self.geo_mult_spin)
        xyz_v.addWidget(QLabel("Atom coordinates (one per line: Symbol X Y Z):"))
        self.geo_xyz_edit = QTextEdit()
        self.geo_xyz_edit.setPlaceholderText("C   0.000   0.000   0.000\nH   0.629   0.629   0.629\n...")
        self.geo_xyz_edit.setMaximumHeight(120)
        self.geo_xyz_edit.setFont(QFont("Courier New", 9))
        xyz_v.addWidget(self.geo_xyz_edit)
        geo_v.addWidget(self.geo_xyz_widget)
        self.geo_xyz_widget.setVisible(False)

        # File path (hidden unless mode == file)
        self.geo_file_widget = QWidget()
        file_row = QHBoxLayout(self.geo_file_widget)
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.addWidget(QLabel("XYZ file path:"))
        self.geo_file_edit = QLineEdit()
        self.geo_file_edit.setPlaceholderText("molecule.xyz")
        file_row.addWidget(self.geo_file_edit)
        geo_v.addWidget(self.geo_file_widget)
        self.geo_file_widget.setVisible(False)

        form.addRow(geo_box)

        # Extra blocks
        form.addRow(QLabel("Additional blocks (%geom, %scf, etc.):"))
        self.step_extra_edit = QTextEdit()
        self.step_extra_edit.setPlaceholderText("%geom\n  MaxIter 200\nend")
        self.step_extra_edit.setMaximumHeight(80)
        self.step_extra_edit.setFont(QFont("Courier New", 9))
        form.addRow(self.step_extra_edit)

        # Note
        self.step_note_edit = QLineEdit()
        self.step_note_edit.setPlaceholderText("Optional comment shown above this step")
        form.addRow("Comment:", self.step_note_edit)

        # Apply button
        apply_btn = QPushButton("Apply Changes to Step")
        apply_btn.clicked.connect(lambda: self._apply_step_edits())
        form.addRow(apply_btn)

        tabs.addTab(step_editor, "Step Editor")

        # --- Variables tab ---
        var_tab = QWidget()
        var_v = QVBoxLayout(var_tab)
        var_info = QLabel("Define Compound variables inserted at the top of the script.\n"
                          "String values will be automatically quoted.")
        var_info.setWordWrap(True)
        var_v.addWidget(var_info)

        self.var_table = QTableWidget(0, 2)
        self.var_table.setHorizontalHeaderLabels(["Variable Name", "Value"])
        self.var_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.var_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        var_v.addWidget(self.var_table)

        var_btn_row = QHBoxLayout()
        add_var_btn = QPushButton("+ Add Variable")
        add_var_btn.clicked.connect(lambda: self._add_variable_row())
        del_var_btn = QPushButton("\u00d7 Remove Selected")
        del_var_btn.clicked.connect(lambda: self._remove_variable_row())
        var_btn_row.addWidget(add_var_btn)
        var_btn_row.addWidget(del_var_btn)
        var_v.addLayout(var_btn_row)

        tabs.addTab(var_tab, "Variables")

        # --- Resources tab ---
        res_tab = QWidget()
        res_form = QFormLayout(res_tab)
        self.res_nprocs_spin = QSpinBox()
        self.res_nprocs_spin.setRange(1, 256)
        self.res_nprocs_spin.setValue(4)
        res_form.addRow("CPUs (nprocs):", self.res_nprocs_spin)

        self.res_memory_spin = QSpinBox()
        self.res_memory_spin.setRange(512, 999999)
        self.res_memory_spin.setValue(4000)
        self.res_memory_spin.setSuffix(" MB")
        res_form.addRow("Memory per CPU (MaxCore):", self.res_memory_spin)

        res_note = QLabel("These values are set at the top level of the input file\n"
                          "(outside the Compound block) as required by ORCA.")
        res_note.setWordWrap(True)
        res_form.addRow(res_note)
        tabs.addTab(res_tab, "Resources")

        return tabs

    def _build_preview_panel(self) -> QWidget:
        panel = QGroupBox("Generated Compound Script")
        v = QVBoxLayout(panel)

        self.preview_edit = QTextEdit()
        self.preview_edit.setReadOnly(True)
        self.preview_edit.setFont(QFont("Courier New", 9))
        v.addWidget(self.preview_edit)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton("↻ Refresh Preview")
        refresh_btn.clicked.connect(self._refresh_preview)
        btn_row.addWidget(refresh_btn)

        copy_btn = QPushButton("Copy to Clipboard")
        copy_btn.clicked.connect(self._copy_preview)
        btn_row.addWidget(copy_btn)

        v.addLayout(btn_row)
        return panel

    # ------------------------------------------------------------------
    # Step management
    # ------------------------------------------------------------------

    def _add_step(self, step: CompoundStep = None):
        if step is None:
            step = CompoundStep(
                label=f"Step {len(self._steps) + 1}",
                job_type="SP",
                method_line="",
                geometry_mode="previous" if self._steps else "inline",
            )
        self._steps.append(step)
        self._refresh_step_list()
        self.step_list.setCurrentRow(len(self._steps) - 1)
        self._refresh_preview()

    def _duplicate_step(self):
        row = self.step_list.currentRow()
        if row < 0 or row >= len(self._steps):
            return
        import copy
        dup = copy.deepcopy(self._steps[row])
        dup.label = f"{dup.label} (copy)"
        self._steps.insert(row + 1, dup)
        self._refresh_step_list()
        self.step_list.setCurrentRow(row + 1)
        self._refresh_preview()

    def _remove_step(self):
        row = self.step_list.currentRow()
        if row < 0 or row >= len(self._steps):
            return
        self._steps.pop(row)
        self._refresh_step_list()
        new_row = min(row, len(self._steps) - 1)
        if new_row >= 0:
            self.step_list.setCurrentRow(new_row)
        self._refresh_preview()

    def _move_step_up(self):
        row = self.step_list.currentRow()
        if row <= 0:
            return
        self._steps[row - 1], self._steps[row] = self._steps[row], self._steps[row - 1]
        self._refresh_step_list()
        self.step_list.setCurrentRow(row - 1)
        self._refresh_preview()

    def _move_step_down(self):
        row = self.step_list.currentRow()
        if row < 0 or row >= len(self._steps) - 1:
            return
        self._steps[row], self._steps[row + 1] = self._steps[row + 1], self._steps[row]
        self._refresh_step_list()
        self.step_list.setCurrentRow(row + 1)
        self._refresh_preview()

    def _refresh_step_list(self):
        self.step_list.clear()
        for i, step in enumerate(self._steps, start=1):
            method_summary = step.method_line[:25] + ("…" if len(step.method_line) > 25 else "")
            text = f"Step {i} │ {step.job_type} │ {method_summary or step.label}"
            item = QListWidgetItem(text)
            self.step_list.addItem(item)

    def _on_step_selected(self, row: int):
        if row < 0 or row >= len(self._steps):
            return
        step = self._steps[row]
        self._populate_editor(step)

    def _populate_editor(self, step: CompoundStep):
        """Fills the step editor widgets from a CompoundStep object."""
        self.step_label_edit.setText(step.label)
        self.step_job_type_combo.setCurrentText(step.job_type)
        self.step_method_edit.setText(step.method_line)
        self.step_extra_edit.setPlainText(step.extra_blocks)
        self.step_note_edit.setText(step.note)

        mode_map = {
            "previous": 0,
            "step_N": 1,
            "inline": 2,
            "file": 3,
        }
        self.geo_mode_combo.setCurrentIndex(mode_map.get(step.geometry_mode, 0))
        self.geo_stepn_spin.setValue(max(1, step.geometry_ref))
        self.geo_xyz_edit.setPlainText(step.geometry_xyz)
        self.geo_charge_spin.setValue(step.charge)
        self.geo_mult_spin.setValue(step.multiplicity)
        self.geo_file_edit.setText(step.geometry_file)

    def _apply_step_edits(self):
        """Reads the editor widgets and updates the current CompoundStep."""
        row = self.step_list.currentRow()
        if row < 0 or row >= len(self._steps):
            return
        step = self._steps[row]
        step.label = self.step_label_edit.text().strip() or f"Step {row + 1}"
        step.job_type = self.step_job_type_combo.currentText()
        step.method_line = self.step_method_edit.text().strip()
        step.extra_blocks = self.step_extra_edit.toPlainText().strip()
        step.note = self.step_note_edit.text().strip()
        step.charge = self.geo_charge_spin.value()
        step.multiplicity = self.geo_mult_spin.value()

        mode_idx = self.geo_mode_combo.currentIndex()
        modes = ["previous", "step_N", "inline", "file"]
        step.geometry_mode = modes[mode_idx]
        step.geometry_ref = self.geo_stepn_spin.value()
        step.geometry_xyz = self.geo_xyz_edit.toPlainText().strip()
        step.geometry_file = self.geo_file_edit.text().strip()

        self._refresh_step_list()
        self.step_list.setCurrentRow(row)
        self._refresh_preview()

    def _on_geo_mode_changed(self, idx: int):
        self.geo_stepn_widget.setVisible(idx == 1)
        self.geo_xyz_widget.setVisible(idx == 2)
        self.geo_file_widget.setVisible(idx == 3)

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------

    def _add_variable_row(self):
        row = self.var_table.rowCount()
        self.var_table.insertRow(row)
        self.var_table.setItem(row, 0, QTableWidgetItem("varName"))
        self.var_table.setItem(row, 1, QTableWidgetItem("value"))

    def _remove_variable_row(self):
        rows = set(idx.row() for idx in self.var_table.selectedIndexes())
        for row in sorted(rows, reverse=True):
            self.var_table.removeRow(row)

    def _collect_variables(self) -> dict[str, str]:
        variables = {}
        for row in range(self.var_table.rowCount()):
            name_item = self.var_table.item(row, 0)
            val_item = self.var_table.item(row, 1)
            if name_item and val_item:
                name = name_item.text().strip()
                val = val_item.text().strip()
                if name:
                    variables[name] = val
        return variables

    # ------------------------------------------------------------------
    # Presets
    # ------------------------------------------------------------------

    def _load_preset(self):
        preset_name = self.preset_combo.currentText()
        preset_steps = config.COMPOUND_PRESETS.get(preset_name, [])
        if self._steps:
            reply = QMessageBox.question(
                self,
                "Load Preset",
                f"This will replace all {len(self._steps)} existing step(s).\n\nContinue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self._steps = [
            CompoundStep(
                label=s.get("label", f"Step {i+1}"),
                job_type=s.get("job_type", "SP"),
                method_line=s.get("method_line", ""),
                geometry_mode=s.get("geometry_mode", "previous"),
                geometry_ref=s.get("geometry_ref", 0),
                extra_blocks=s.get("extra_blocks", ""),
                note=s.get("note", ""),
            )
            for i, s in enumerate(preset_steps)
        ]
        self._refresh_step_list()
        if self._steps:
            self.step_list.setCurrentRow(0)
        self._refresh_preview()

    # ------------------------------------------------------------------
    # Preview & generation
    # ------------------------------------------------------------------

    def _collect_generator(self) -> CompoundGenerator:
        gen = CompoundGenerator()
        gen.set_steps(self._steps)
        gen.set_variables(self._collect_variables())
        gen.set_resources(
            nprocs=self.res_nprocs_spin.value(),
            memory_mb=self.res_memory_spin.value(),
        )
        return gen

    def _refresh_preview(self):
        if not self._steps:
            self.preview_edit.setPlainText("# No steps defined yet.\n# Use 'Add Step' or load a preset.")
            return
        gen = self._collect_generator()
        try:
            script = gen.generate_compound_block_only()
            self.preview_edit.setPlainText(script)
        except Exception as e:
            self.preview_edit.setPlainText(f"# Error generating preview:\n# {e}")

    def _copy_preview(self):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.preview_edit.toPlainText())

    def _generate_and_emit(self):
        if not self._steps:
            QMessageBox.warning(self, "No Steps", "Please add at least one step before generating.")
            return
        gen = self._collect_generator()
        full_input = gen.generate_full_input()
        self.compound_ready.emit(full_input)

    # ------------------------------------------------------------------
    # Public helpers used by MainWindow
    # ------------------------------------------------------------------

    def get_full_input(self) -> str:
        """Returns the complete ORCA input file text."""
        return self._collect_generator().generate_full_input()

    def set_coordinates_from_main(self, xyz_text: str, charge: int = 0, mult: int = 1):
        """Called by MainWindow to pre-fill step 1 geometry from the Coordinates tab."""
        if not self._steps:
            return
        step = self._steps[0]
        if step.geometry_mode == "inline":
            # Strip the header lines from XYZ block if present
            lines = [l.strip() for l in xyz_text.strip().splitlines() if l.strip()]
            try:
                # Try to detect XYZ format (first line is atom count)
                int(lines[0])
                step.geometry_xyz = "\n".join(lines[2:])  # skip count + comment
            except (ValueError, IndexError):
                step.geometry_xyz = "\n".join(lines)
            step.charge = charge
            step.multiplicity = mult
            if self.step_list.currentRow() == 0:
                self._populate_editor(step)

    # ------------------------------------------------------------------
    # Method Builder helpers
    # ------------------------------------------------------------------

    def _on_mb_method_changed(self, method: str):
        """Switch the stacked pane and show/hide basis/dispersion/gCP rows."""
        idx_map = {
            "DFT": 0,
            "HF": 1,
            "Semi-Empirical": 2,
            "xTB": 3,
            "Composite (3c)": 4,
        }
        self.mb_stack.setCurrentIndex(idx_map.get(method, 0))

        # Composite and SE/xTB don't use an explicit basis set
        needs_basis = method in ("DFT", "HF")
        self.mb_basis_combo.setVisible(needs_basis)
        if self.mb_basis_row_label:
            self.mb_basis_row_label.setVisible(needs_basis)

        # Dispersion only meaningful for DFT (and some HF)
        needs_disp = method in ("DFT", "HF")
        self.mb_dispersion_combo.setVisible(needs_disp)

        # gCP only for DFT/HF
        needs_gcp = method in ("DFT", "HF")
        self.mb_gcp_combo.setVisible(needs_gcp)
        if self.mb_gcp_label:
            self.mb_gcp_label.setVisible(needs_gcp)

    def _update_mb_gcp_options(self, method: str):
        """Swap gCP level list between DFT and HF entries."""
        current = self.mb_gcp_combo.currentText()
        self.mb_gcp_combo.blockSignals(True)
        self.mb_gcp_combo.clear()
        if method == "HF":
            self.mb_gcp_combo.addItems(["None"] + config.GCP_HF_LEVELS[1:])
        else:
            self.mb_gcp_combo.addItems(["None"] + config.GCP_DFT_LEVELS[1:])
        # Restore previous selection if still valid
        idx = self.mb_gcp_combo.findText(current)
        self.mb_gcp_combo.setCurrentIndex(max(0, idx))
        self.mb_gcp_combo.blockSignals(False)

    def _build_keyword_from_builder(self):
        """Assemble the keyword string from all Method Builder widgets and set it in the Keywords field."""
        method = self.mb_method_combo.currentText()
        parts = []

        if method == "Composite (3c)":
            # Composite methods are standalone — no job type prefix needed here
            # (job type is handled separately in the step)
            parts.append(self.mb_composite_combo.currentText())
        elif method == "DFT":
            func = self.mb_dft_func_combo.currentText()
            if not func.startswith("--"):
                parts.append(func)
            basis = self.mb_basis_combo.currentText()
            if not basis.startswith("--"):
                parts.append(basis)
            disp = self.mb_dispersion_combo.currentText()
            if disp and disp != "None":
                parts.append(disp)
            gcp = self.mb_gcp_combo.currentText()
            if gcp and gcp != "None":
                parts.append(f"GCP({gcp})")
        elif method == "HF":
            parts.append(self.mb_hf_combo.currentText())
            basis = self.mb_basis_combo.currentText()
            if not basis.startswith("--"):
                parts.append(basis)
            disp = self.mb_dispersion_combo.currentText()
            if disp and disp != "None":
                parts.append(disp)
            gcp = self.mb_gcp_combo.currentText()
            if gcp and gcp != "None":
                parts.append(f"GCP({gcp})")
        elif method == "Semi-Empirical":
            parts.append(self.mb_se_combo.currentText())
        elif method == "xTB":
            parts.append(self.mb_xtb_combo.currentText())

        # Solvation (appended for any method)
        solv_model = self.mb_solv_model_combo.currentText()
        if solv_model and solv_model != "None":
            solvent = self.mb_solvent_combo.currentText()
            parts.append(f"{solv_model}({solvent})" if solvent else solv_model)

        keyword_line = " ".join(p for p in parts if p)
        self.step_method_edit.setText(keyword_line)
