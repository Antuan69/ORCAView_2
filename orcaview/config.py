'''
Configuration file for ORCAView.

This file contains static data used to populate the UI, such as lists of
job types, methods, basis sets, and solvents. Separating this data from the
main application logic makes the code cleaner and easier to maintain.
'''

JOB_TYPES = {
    "Single Point": "SP",
    "Geometry Optimization": "Opt",
    "Frequency Analysis": "Freq",
    "Transition State Search": "OptTS",
    "NEB": "NEB",
    "IRC": "IRC",
    "GOAT": "GOAT"
}

# ORCA 6.1 Composite (3c) methods — self-contained, no basis/functional needed
COMPOSITE_METHODS = [
    "HF-3c",       # HF + MINIX + D3BJ + gCP — smallest/fastest
    "B97-3c",      # B97/def2-mTZVP + D3BJ(ATM) + SRB
    "r2SCAN-3c",   # r2SCAN/def2-mTZVPP + D4 + gCP — "Swiss Army Knife"
    "PBEh-3c",     # PBEh/def2-mSVP + D3BJ + gCP
    "B3LYP-3c",    # B3LYP/def2-mSVP + D3BJ(ATM) + gCP
    "wB97X-3c",    # wB97X-V/vDZP + D4 — near QZ quality
]

# gCP levels per ORCA 6.1 manual Table 2.50
# Key = display label, Value = (HF_keyword, DFT_keyword)
# None means not supported for that method type
GCP_LEVELS = {
    "None":         (None,            None),
    "MINIS":        ("HF/MINIS",      "DFT/MINIS"),
    "SV":           ("HF/SV",         "DFT/SV"),
    "6-31G(d)":     ("HF/631GD",      "DFT/631GD"),
    "6-31G(d)+LANL":"",               # DFT only — handled in tab
    "def2-SV(P)":   (None,            "DFT/SV(P)"),
    "def2-SVP":     ("HF/SVP",        "DFT/SVP"),
    "def2-TZVP":    ("HF/TZ",         "DFT/TZ"),
}

# For the dropdown we separate HF and DFT entries cleanly
GCP_HF_LEVELS = [
    "None",
    "HF/MINIS",
    "HF/SV",
    "HF/631GD",
    "HF/SVP",
    "HF/TZ",
]

GCP_DFT_LEVELS = [
    "None",
    "DFT/MINIS",
    "DFT/SV",
    "DFT/631GD",
    "DFT/LANL",
    "DFT/SV(P)",
    "DFT/SVP",
    "DFT/TZ",
]

# Compound workflow presets
# Each preset is a list of step dicts with keys:
#   job_type, method_line, geometry_mode, geometry_ref, extra_blocks, note
COMPOUND_PRESETS = {
    "Blank": [],
    "Opt -> SP (low to high level)": [
        {
            "label": "Geometry Optimization",
            "job_type": "Opt",
            "method_line": "B3LYP D3BJ def2-SVP",
            "geometry_mode": "inline",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 1: Optimize geometry at an affordable level",
        },
        {
            "label": "Single Point (high level)",
            "job_type": "SP",
            "method_line": "DLPNO-CCSD(T) def2-TZVPP TightSCF",
            "geometry_mode": "previous",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 2: Single point on optimized geometry at high level",
        },
    ],
    "Opt + Freq": [
        {
            "label": "Geometry Optimization",
            "job_type": "Opt",
            "method_line": "B3LYP D3BJ def2-SVP",
            "geometry_mode": "inline",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 1: Optimize the geometry",
        },
        {
            "label": "Frequency Analysis",
            "job_type": "Freq",
            "method_line": "B3LYP D3BJ def2-SVP",
            "geometry_mode": "previous",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 2: Compute vibrational frequencies on optimized structure",
        },
    ],
    "Opt + Freq + SP (thermochemistry)": [
        {
            "label": "Geometry Optimization",
            "job_type": "Opt",
            "method_line": "r2SCAN-3c",
            "geometry_mode": "inline",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 1: Optimize with r2SCAN-3c",
        },
        {
            "label": "Frequency Analysis",
            "job_type": "Freq",
            "method_line": "r2SCAN-3c",
            "geometry_mode": "previous",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 2: Frequencies (zero-point energy, thermochemistry)",
        },
        {
            "label": "Single Point (high accuracy)",
            "job_type": "SP",
            "method_line": "DLPNO-CCSD(T) def2-TZVPP TightSCF",
            "geometry_mode": "previous",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 3: High-level single point for accurate energy",
        },
    ],
    "TS Search + IRC": [
        {
            "label": "Transition State Search",
            "job_type": "OptTS",
            "method_line": "B3LYP D3BJ def2-SVP",
            "geometry_mode": "inline",
            "geometry_ref": 0,
            "extra_blocks": '%geom\n  Calc_Hess true\n  MaxIter 50\nend',
            "note": "Step 1: Locate transition state",
        },
        {
            "label": "IRC Calculation",
            "job_type": "IRC",
            "method_line": "B3LYP D3BJ def2-SVP",
            "geometry_mode": "previous",
            "geometry_ref": 0,
            "extra_blocks": "",
            "note": "Step 2: Intrinsic reaction coordinate from the TS",
        },
    ],
}

METHODS = ["DFT", "HF", "Semi-Empirical", "xTB"]

DFT_FUNCTIONALS = {
    "Hybrid": ["B3LYP", "PBE0", "TPSSh", "HSE06", "CAM-B3LYP", "wB97X-D3"],
    "GGA": ["BP86", "PBE", "revPBE", "B97-D3"],
    "Meta-GGA": ["TPSS", "revTPSS", "M06-L", "SCAN"],
    "Double-Hybrid": ["B2PLYP", "DSD-PBEP86-D3"]
}

BASIS_SETS = {
    "Pople": ["6-31G(d)", "6-311G(d,p)", "6-311++G(2d,2p)"],
    "Dunning": ["cc-pVDZ", "aug-cc-pVDZ", "cc-pVTZ", "aug-cc-pVTZ"],
    "Karlsruhe": ["def2-SVP", "def2-TZVP", "def2-QZVP"]
}

SEMIEMPIRICAL_METHODS = {
    "AM1": "AM1",
    "PM3": "PM3",
    "MNDO": "MNDO",
    "OM3": "OM3",
    "PM7": "PM7",
    "GFN2-xTB": "GFN2-xTB"
}

XTB_METHODS = {
    "GFN1-xTB": "GFN1-xTB",
    "GFN2-xTB": "GFN2-xTB"
}

SOLVATION_MODELS = {
    "xTB": ["None", "ALPB", "DDCOSMO", "CPCMX"],
    "Other": ["None", "CPCM", "SMD"]
}

SOLVENTS_BY_MODEL = {
    "None": [],
    "ALPB": [
        "1,4-dioxane", "1-octanol", "acetone", "acetonitrile", "aniline", "benzaldehyde", "benzene", 
        "carbon disulfide", "chloroform", "dichloromethane", "diethyl ether", "n,n-dimethylformamide", 
        "dimethylsulfoxide", "ethanol", "ethyl acetate", "furan", "n-hexadecane", "n-hexane", 
        "methanol", "nitromethane", "octanol(wet)", "phenol", "tetrahydrofuran", "toluene", "water"
    ],
    "ddCOSMO": [
        "1,4-dioxane", "1-octanol", "acetone", "acetonitrile", "aniline", "benzaldehyde", "benzene",
        "carbon disulfide", "chloroform", "conductor", "dichloromethane", "diethyl ether",
        "n,n-dimethylformamide", "dimethylsulfoxide", "ethanol", "ethyl acetate", "furan",
        "n-hexadecane", "n-hexane", "methanol", "nitromethane", "octanol(wet)", "phenol",
        "tetrahydrofuran", "toluene", "water"
    ],
    "CPCMX": [
        "1,2,4-trimethylbenzene", "1,2-dichloroethane", "1-butanol", "1-chlorohexane", "1-decanol", 
        "1-fluorooctane", "1-heptanol", "1-hexanol", "1-iodohexadecane", "1-nonanol", "1-octanol", 
        "1-pentanol", "1-propanol", "2,2,4-trimethylpentane", "2,6-dimethylpyridine", "2-butanol", 
        "2-methoxyethanol", "2-methyl-1-propanol", "2-methylpyridine", "2-propanol", 
        "4-methyl-2-pentanone", "acetic acid", "acetonitrile", "acetophenone", "aniline", "anisole", 
        "benzene", "benzonitrile", "benzyl alcohol", "bromobenzene", "bromoethane", "bromoform", 
        "butanone", "butyl ethanoate", "n-butylbenzene", "sec-butylbenzene", "tert-butylbenzene", 
        "carbon disulfide", "carbon tetrachloride", "chlorobenzene", "chloroform", "m-cresol", 
        "cyclohexane", "cyclohexanone", "decalin", "n-decane", "dibromomethane", "dibutylether", 
        "o-dichlorobenzene", "dichloromethane", "diethyl ether", "diisopropyl ether", 
        "n,n-dimethylacetamide", "n,n-dimethylformamide", "dimethylsulfoxide", "diphenylether", 
        "n-dodecane", "ethanol", "ethyl acetate", "ethyl phenyl ether", "ethylbenzene", 
        "fluorobenzene", "n-heptane", "n-hexadecane", "n-hexane", "iodobenzene", "isopropylbenzene", 
        "p-isopropyltoluene", "mesitylene", "methanol", "n-methylformamide", "nitrobenzene", 
        "nitroethane", "nitromethane", "o-nitrotoluene", "n-nonane", "n-octane", 
        "n-pentadecane", "n-pentane", "perfluorobenzene", "phenol", "pyridine", 
        "tetrachloroethene", "tetrahydrofuran", "tetrahydrothiophene-s,s-dioxide", "tetralin", 
        "toluene", "tributylphosphate", "triethylamine", "n-undecane", "water", "xylene"
    ],
    "CPCM": [
        "1,1,1-trichloroethane", "1,1,2-trichloroethane", "1,2,4-trimethylbenzene",
        "1,2-dibromoethane", "1,2-dichloroethane", "1,2-ethanediol", "1,4-dioxane",
        "1-bromo-2-methylpropane", "1-bromooctane", "1-bromopentane", "1-bromopropane",
        "1-butanol", "1-chlorohexane", "1-chloropentane", "1-chloropropane", "1-decanol",
        "1-fluorooctane", "1-heptanol", "1-hexanol", "1-hexene", "1-hexyne", "1-iodobutane",
        "1-iodohexadecane", "1-iodopentane", "1-iodopropane", "1-nitropropane", "1-nonanol",
        "1-octanol", "1-pentanol", "1-pentene", "1-propanol", "2,2,2-trifluoroethanol",
        "2,2,4-trimethylpentane", "2,4-dimethylpentane", "2,4-dimethylpyridine",
        "2,6-dimethylpyridine", "2-bromopropane", "2-butanol", "2-chlorobutane",
        "2-heptanone", "2-hexanone", "2-methoxyethanol", "2-methyl-1-propanol",
        "2-methyl-2-propanol", "2-methylpentane", "2-methylpyridine", "2-nitropropane",
        "2-octanone", "2-pentanone", "2-propanol", "2-propen-1-ol", "e-2-pentene",
        "3-methylpyridine", "3-pentanone", "4-heptanone", "4-methyl-2-pentanone",
        "4-methylpyridine", "5-nonanone", "acetic acid", "acetone", "acetonitrile",
        "acetophenone", "ammonia", "aniline", "anisole", "benzaldehyde", "benzene",
        "benzonitrile", "benzyl alcohol", "bromobenzene", "bromoethane", "bromoform",
        "butanal", "butanoic acid", "butanone", "butanonitrile", "butyl ethanoate",
        "butylamine", "n-butylbenzene", "sec-butylbenzene", "tert-butylbenzene",
        "carbon disulfide", "carbon tetrachloride", "chlorobenzene", "chloroform",
        "a-chlorotoluene", "o-chlorotoluene", "conductor", "m-cresol", "o-cresol",
        "cyclohexane", "cyclohexanone", "cyclopentane", "cyclopentanol", "cyclopentanone",
        "decalin", "cis-decalin", "n-decane", "dibromomethane", "dibutylether",
        "o-dichlorobenzene", "e-1,2-dichloroethene", "z-1,2-dichloroethene",
        "dichloromethane", "diethyl ether", "diethyl sulfide", "diethylamine",
        "diiodomethane", "diisopropyl ether", "cis-1,2-dimethylcyclohexane",
        "dimethyl disulfide", "n,n-dimethylacetamide", "n,n-dimethylformamide",
        "dimethylsulfoxide", "diphenylether", "dipropylamine", "n-dodecane",
        "ethanethiol", "ethanol", "ethyl acetate", "ethyl methanoate", "ethyl phenyl ether",
        "ethylbenzene", "fluorobenzene", "formamide", "formic acid", "n-heptane",
        "n-hexadecane", "n-hexane", "hexanoic acid", "iodobenzene", "iodoethane",
        "iodomethane", "isopropylbenzene", "p-isopropyltoluene", "mesitylene", "methanol",
        "methyl benzoate", "methyl butanoate", "methyl ethanoate", "methyl methanoate",
        "methyl propanoate", "n-methylaniline", "methylcyclohexane", "n-methylformamide",
        "nitrobenzene", "nitroethane", "nitromethane", "o-nitrotoluene", "n-nonane",
        "n-octane", "n-pentadecane", "pentanal", "n-pentane", "pentanoic acid",
        "pentyl ethanoate", "pentylamine", "perfluorobenzene", "phenol", "propanal",
        "propanoic acid", "propanonitrile", "propyl ethanoate", "propylamine", "pyridine",
        "tetrachloroethene", "tetrahydrofuran", "tetrahydrothiophene-s,s-dioxide",
        "tetralin", "thiophene", "thiophenol", "toluene", "trans-decalin",
        "tributylphosphate", "trichloroethene", "triethylamine", "n-undecane", "water",
        "xylene", "m-xylene", "o-xylene", "p-xylene"
    ],
    "SMD": [
        "1,1,1-trichloroethane", "1,1,2-trichloroethane", "1,2,4-trimethylbenzene",
        "1,2-dibromoethane", "1,2-dichloroethane", "1,2-ethanediol", "1,4-dioxane",
        "1-bromo-2-methylpropane", "1-bromooctane", "1-bromopentane", "1-bromopropane",
        "1-butanol", "1-chlorohexane", "1-chloropentane", "1-chloropropane", "1-decanol",
        "1-fluorooctane", "1-heptanol", "1-hexanol", "1-hexene", "1-hexyne", "1-iodobutane",
        "1-iodohexadecane", "1-iodopentane", "1-iodopropane", "1-nitropropane", "1-nonanol",
        "1-octanol", "1-pentanol", "1-pentene", "1-propanol", "2,2,2-trifluoroethanol",
        "2,2,4-trimethylpentane", "2,4-dimethylpentane", "2,4-dimethylpyridine",
        "2,6-dimethylpyridine", "2-bromopropane", "2-butanol", "2-chlorobutane",
        "2-heptanone", "2-hexanone", "2-methoxyethanol", "2-methyl-1-propanol",
        "2-methyl-2-propanol", "2-methylpentane", "2-methylpyridine", "2-nitropropane",
        "2-octanone", "2-pentanone", "2-propanol", "2-propen-1-ol", "e-2-pentene",
        "3-methylpyridine", "3-pentanone", "4-heptanone", "4-methyl-2-pentanone",
        "4-methylpyridine", "5-nonanone", "acetic acid", "acetone", "acetonitrile",
        "acetophenone", "aniline", "anisole", "benzaldehyde", "benzene",
        "benzonitrile", "benzyl alcohol", "bromobenzene", "bromoethane", "bromoform",
        "butanal", "butanoic acid", "butanone", "butanonitrile", "butyl ethanoate",
        "butylamine", "n-butylbenzene", "sec-butylbenzene", "tert-butylbenzene",
        "carbon disulfide", "carbon tetrachloride", "chlorobenzene", "chloroform",
        "a-chlorotoluene", "o-chlorotoluene", "m-cresol", "o-cresol", "cyclohexane",
        "cyclohexanone", "cyclopentane", "cyclopentanol", "cyclopentanone", "decalin",
        "cis-decalin", "n-decane", "dibromomethane", "dibutylether", "o-dichlorobenzene",
        "e-1,2-dichloroethene", "z-1,2-dichloroethene", "dichloromethane", "diethyl ether",
        "diethyl sulfide", "diethylamine", "diiodomethane", "diisopropyl ether",
        "cis-1,2-dimethylcyclohexane", "dimethyl disulfide", "n,n-dimethylacetamide",
        "n,n-dimethylformamide", "dimethylsulfoxide", "diphenylether", "dipropylamine",
        "n-dodecane", "ethanethiol", "ethanol", "ethyl acetate", "ethyl methanoate",
        "ethyl phenyl ether", "ethylbenzene", "fluorobenzene", "formamide", "formic acid",
        "n-heptane", "n-hexadecane", "n-hexane", "hexanoic acid", "iodobenzene",
        "iodoethane", "iodomethane", "isopropylbenzene", "p-isopropyltoluene", "mesitylene",
        "methanol", "methyl benzoate", "methyl butanoate", "methyl ethanoate",
        "methyl methanoate", "methyl propanoate", "n-methylaniline", "methylcyclohexane",
        "n-methylformamide", "nitrobenzene", "nitroethane", "nitromethane",
        "o-nitrotoluene", "n-nonane", "n-octane", "n-pentadecane", "pentanal",
        "n-pentane", "pentanoic acid", "pentyl ethanoate", "pentylamine", "perfluorobenzene",
        "propanal", "propanoic acid", "propanonitrile", "propyl ethanoate", "propylamine",
        "pyridine", "tetrachloroethene", "tetrahydrofuran",
        "tetrahydrothiophene-s,s-dioxide", "tetralin", "thiophene", "thiophenol",
        "toluene", "trans-decalin", "tributylphosphate", "trichloroethene", "triethylamine",
        "n-undecane", "water", "xylene", "m-xylene", "o-xylene", "p-xylene"
    ],
    "CPCMX": ["Acetonitrile", "DMSO", "H2O", "Methanol", "THF"],
    "DDCOSMO": ["acetone", "acetonitrile", "h2o", "hexane", "methanol", "toluene"]
}
