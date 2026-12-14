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


def prepare(run, inputs, region):
    from Bio import SeqIO
    run.mkdir(parents=True, exist_ok=False)
    for folder in ("Individuals", "Sequences/Relative", "Constructs", "Energies/temp",
                   "Fragility", "Executions"):
        (run / folder).mkdir(parents=True)
    for folder in ("src", "Sequences/Reference"):
        shutil.copytree(ENGINE / folder, run / folder, ignore=shutil.ignore_patterns("__pycache__"))
    refs = read(ENGINE / "Sequences/reference_sequence_information.json")
    settings = read(run / "src/settings.json")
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
    write(run / "manifest.json", {"samples": hashes, "reference": [ref, region],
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


def finish(run):
    subprocess.run([sys.executable, str(PREP / "run_pipeline.py"), "report", str(run)], check=True)
    tmp = run.with_suffix(".partial")
    with tarfile.open(tmp, "w:gz") as archive:
        for name in ("manifest.json", "report", "src/settings.json", "Sequences/reference_sequence_information.json",
                     "Executions", "Fragility", "Energies", "Constructs", "Sequences/Relative"):
            archive.add(run / name, arcname=name)
    tmp.rename(run.with_suffix(".tar.gz"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=PREP / "fastas")
    parser.add_argument("--region", choices=["Short_Test", "Full"], default="Short_Test")
    parser.add_argument("--engine", choices=["native", "docker"], default="native")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    run = args.output.resolve() / uuid.uuid4().hex
    print(f"Run directory: {run}", flush=True)
    prepare(run, args.input, args.region)
    calculate(run, args.engine)
    finish(run)
    print(f"Verified archive: {run.with_suffix('.tar.gz')}")


if __name__ == "__main__":
    main()
