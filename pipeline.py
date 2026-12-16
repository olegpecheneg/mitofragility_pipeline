"""Run a pinned MitoFragilityScore checkout in a fresh directory per experiment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import uuid

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "MitoFragilityScore"
PREP = ROOT / "DataPreparing"


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def install_model(src):
    """Adapt only the isolated copy. Abort on incompatible upstream changes."""
    shutil.copyfile(ROOT / "diid.py", src / "diid.py")
    for kind in ("Reference", "Relative"):
        path = src / (kind + "SequenceConstructGenerator.py")
        code = path.read_text()
        start = code.index("    window_1 = arm_2_sequence[::-1]")
        end = code.index("\n", code.index("    return ", start))
        if "window_6" not in code[start:end]:
            raise RuntimeError(f"Unknown generator layout in {path}")
        path.write_text(code[:start] + """    from diid import oriented_windows
    return oriented_windows(arm_1_sequence, arm_2_sequence, arm_3_sequence, arm_4_sequence)""" + code[end:])
    path = src / "SequenceEnergiesCalculator.py"
    code = path.read_text()
    code = (code[:code.index("def calculate_construct_energy(")] +
            "from diid import calculate_construct_energy\n\n" +
            code[code.index("def constructs_parallel_thread("):])
    old = "construct_ID, energies[0], energies[1], energies[2]"
    if code.count(old) != 1:
        raise RuntimeError("Unknown energy output layout")
    path.write_text(code.replace(old, "construct_ID, *energies"))
    path = src / "UtilitiesFunction.py"
    code = path.read_text()
    old = '["ConstructID", "EnergyLeft", "EnergyRight", "Energy"]'
    if code.count(old) != 1:
        raise RuntimeError("Unknown energy header")
    path.write_text(code.replace(old, old[:-1] + ', "PairsI", "PairsD", "Duplex", "energy_ii_only", "energy_dd_only"]'))


STEP_KEYS = ("CenterStepSize", "Loop1StepSize", "Loop2StepSize")


def grid(settings, steps=None):
    spec = settings["Construct Generation Specifications"]
    if steps is not None:
        if len(steps) != 3 or any(s < 1 for s in steps):
            raise ValueError("All three grid steps must be positive integers")
        spec.update(zip(STEP_KEYS, steps))
    return spec


def count_reference(length, spec):
    """Count original engine coordinates without constructing individual rows."""
    size = spec["ArmSize"]
    gap = spec["Loop1MinimalSize"]
    h, u, v = (spec[key] for key in STEP_KEYS)
    total = 0
    for center in range(size, length - 3*size - gap, h):
        free = length - center - 1 - 3*size - gap
        # Loop 1 and loop 2 consume the same remaining sequence budget.
        for offset in range(0, min(free, spec["Loop2MaximalSize"])+1, v):
            total += 1 + (free - offset)//u
    return total


def prepare(run, inputs, region, steps=None, mode="diid"):
    from Bio import SeqIO
    run.mkdir(parents=True, exist_ok=False)
    for folder in ("Individuals", "Sequences/Relative", "Constructs", "Energies/temp",
                   "Fragility", "Executions"):
        (run / folder).mkdir(parents=True)
    for folder in ("src", "Sequences/Reference"):
        shutil.copytree(ENGINE / folder, run / folder, ignore=shutil.ignore_patterns("__pycache__"))
    if mode == "diid":
        install_model(run / "src")
    elif mode != "upstream":
        raise ValueError(f"Unknown report mode: {mode}")
    refs = read(ENGINE / "Sequences/reference_sequence_information.json")
    settings = read(run / "src/settings.json")
    spec = grid(settings, steps)
    ref = settings["ReferenceSequence"][0]
    info = refs[ref]
    if region == "Full":
        length = len(SeqIO.read(run / "Sequences" / info["Path"], "fasta"))
        # Upstream slices [start-1:end-1], excluding the last index.
        info["SubSequences"]["Full"] = [1, length + 1]
    if region not in info["SubSequences"]:
        raise ValueError(f"Unknown reference region: {region}")
    write(run / "Sequences/reference_sequence_information.json", refs)
    settings["ReferenceSequence"] = [ref, region]
    settings["IndividualsGroup"] = "Samples"
    write(run / "src/settings.json", settings)
    samples = {}
    hashes = {}
    for path in sorted(inputs.glob("*.fasta")):
        name = path.stem
        if name == "_cohort" or not re.fullmatch(r"[a-zA-Z0-9_]+", name):
            raise ValueError(f"Use letters, digits and underscores for sample IDs: {name}")
        target = run / "Individuals" / path.name
        shutil.copyfile(path, target)
        seq = SeqIO.read(target, "fasta").seq
        if not seq or set(str(seq)) - set("ACGTN"):
            raise ValueError(f"Invalid FASTA: {path}")
        samples[name] = [ref, path.name]
        hashes[name] = hashlib.sha256(target.read_bytes()).hexdigest()
    if not samples:
        raise ValueError(f"No *.fasta in {inputs}")
    write(run / "Individuals/group_file.json", {"Samples": list(samples)})
    write(run / "Individuals/individuals_information.json", samples)
    write(run / "manifest.json", {"grid": spec, "mode": mode,
                                  "model": "oriented" if mode == "diid" else "upstream",
                                  "parameters": "DNA Mathews 2004" if mode == "diid" else "ViennaRNA defaults",
                                  "temperature_c": 37.0, "samples": hashes, "reference": [ref, region],
                                  "interval": info["SubSequences"][region]})


def calculate(run, engine):
    if engine == "native":
        env = os.environ.copy()
        env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
        subprocess.run([sys.executable, "MitoFragilityScore.py"], cwd=run / "src",
                       env=env, check=True)
    else:
        subprocess.run(["bash", str(ROOT / "scripts/build.sh")], check=True)
        subprocess.run(["docker", "run", "--rm", "--network", "none",
                        "--user", f"{os.getuid()}:{os.getgid()}",
                        "-v", f"{run}:/work", "-w", "/work/src", "--entrypoint", "python",
                        "mitofragility:local", "MitoFragilityScore.py"], check=True)
    logs = list(run.glob("Executions/*/*-process_log.txt"))
    if len(logs) != 1 or "Ending Application sucessfully" not in logs[0].read_text():
        raise RuntimeError(f"Engine did not finish cleanly. Inspect {run}/Executions")


def finish(run, label=None):
    subprocess.run([sys.executable, str(PREP / "run_pipeline.py"), "report", str(run)], check=True)
    if label:
        index = run / "report/index.html"
        html = index.read_text(encoding="utf8")
        html = re.sub(r"(</h1>)", rf"\1<p><strong>{label}</strong></p>", html, count=1, flags=re.I)
        index.write_text(html, encoding="utf8")
    tmp = run.with_suffix(".partial")
    with tarfile.open(tmp, "w:gz") as archive:
        for name in ("manifest.json", "report", "src/settings.json", "Sequences/reference_sequence_information.json",
                     "Executions", "Fragility", "Energies", "Constructs", "Sequences/Relative"):
            archive.add(run / name, arcname=name)
    tmp.rename(run.with_suffix(".tar.gz"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["upstream", "diid", "fast"], default="diid",
                        help="Upstream, oriented DNA (default: diid), or experimental native SNV scan")
    parser.add_argument("--input", type=Path, default=PREP / "fastas")
    parser.add_argument("--region", choices=["Short_Test", "Full"], default="Short_Test")
    parser.add_argument("--engine", choices=["native", "docker"], default="native")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--steps", nargs=3, type=int, metavar=("CENTER", "LOOP1", "LOOP2"),
                        help="Positive strides in bp for the center, arm 3 and arm 4")
    parser.add_argument("--count-only", action="store_true", help="Count REF rows without launching the engine")
    parser.add_argument("--workers", type=int, help="fast only, processes across samples")
    parser.add_argument("--pairs", action="store_true", help="fast only, save paired rows")
    args = parser.parse_args()
    if args.mode == "fast":
        if args.engine != "native" or args.count_only:
            parser.error("fast requires native execution and does not enumerate the full REF grid")
        if args.workers is not None and args.workers < 1:
            parser.error("--workers must be positive")
        if not (ROOT / "blocks.so").is_file() or not (ROOT / "fastscan.py").is_file():
            parser.error("fast requires a native build in the experimental checkout. See FAST_RU.md")
    elif args.pairs or args.workers is not None:
        parser.error("--pairs and --workers require --mode fast")
    if args.steps and min(args.steps) < 1:
        parser.error("--steps requires three positive integers")
    if args.count_only:
        from Bio import SeqIO
        settings = read(ENGINE / "src/settings.json")
        spec = grid(settings, args.steps)
        info = read(ENGINE / "Sequences/reference_sequence_information.json")[settings["ReferenceSequence"][0]]
        if args.region == "Full":
            length = len(SeqIO.read(ENGINE / "Sequences" / info["Path"], "fasta"))
        else:
            lo,hi = info["SubSequences"][args.region]
            length = hi-lo
        print(json.dumps({"mode": args.mode, "region": args.region, "grid":spec, "ref_constructs": count_reference(length, spec)}))
        return
    run = args.output.resolve() / uuid.uuid4().hex
    print(f"Run directory: {run}", flush=True)
    if args.mode == "fast":
        command = [sys.executable, str(ROOT / "fastscan.py"), "--input", str(args.input),
                   "--output", str(run), "--region", args.region,
                   "--workers", str(args.workers or 1)]
        if args.steps:
            command.extend(["--steps", *map(str, args.steps)])
        if args.pairs:
            command.append("--pairs")
        subprocess.run(command, check=True)
        return
    prepare(run, args.input, args.region, args.steps, args.mode)
    calculate(run, args.engine)
    label = ("Upstream MitoFragilityScore · ViennaRNA defaults" if args.mode == "upstream"
             else "DIID · oriented · DNA Mathews 2004")
    print(f"Scoring: {label}")
    finish(run, label)
    print(f"Verified archive: {run.with_suffix('.tar.gz')}")


if __name__ == "__main__":
    main()
