import json
from pathlib import Path

project_path = Path("/home/gdzhobadze/projects/MitoFragility")
sequences_dir = project_path / "MitoFragilityScore" / "Individuals"
individuals_dir = project_path / "MitoFragilityScore" / "Individuals"

fasta_files = list(sequences_dir.glob("*.fasta"))
individual_names = [f.stem for f in fasta_files]

# Update group_file.json
group_data = {"Test_group": individual_names}
with open(individuals_dir / "group_file.json", 'w') as f:
    json.dump(group_data, f, indent=4)

# Update individuals_information.json
individuals_info = {}
for individual in individual_names:
    individuals_info[individual] = ["g38_Mt", f"{individual}.fasta"]

with open(individuals_dir / "individuals_information.json", 'w') as f:
    json.dump(individuals_info, f, indent=2)

print("JSON files updated")
