# Healthcare data checks

I built a small tool to check synthetic healthcare data files for common quality problems.
I am pursuing a PhD in Healthcare AI at Medi-Caps University. I started in July 2026.

I built this small tool with my own original code.
I use synthetic data only.
I do not use real patient data.
I do not use employer data or employer code.

## Run it

python3 validate.py sample_synthetic.csv

It exits with code 0 when the checks pass.
It exits with code 1 when a check fails.
It exits with code 2 when the command is wrong or the file cannot be read.

Try the bad synthetic file too.

python3 validate.py sample_synthetic_bad.csv

It also reads a synthetic FHIR-like JSON Bundle.

python3 validate.py sample_synthetic_bundle.json
python3 validate.py sample_synthetic_bundle_bad.json

## Checks

I check for a duplicate patient ID, a missing patient ID, and a missing code.
I check for a load date before the event date.
I check for a bad date, a missing date, a missing column, and empty input.
This first version expects one row per patient. A patient who appears twice is flagged.

For a FHIR-like Bundle I check the Bundle shape and empty bundles.
I check Patient IDs are present and unique.
I check birthDate is a real date, is not in the future, and gives an age of at most 120 years.
I check each Observation has a code.
I check each Observation subject points to a Patient in the same Bundle.
I check the Observation date parses and is not before that Patient birthDate.
This is a small synthetic check. It is not a full FHIR validator.

## Tests

python3 -m unittest -v

## Licence

I share this tool under the MIT licence. See the LICENSE file.

## Sponsorship

I have not turned on sponsorship yet.
I will only turn it on after I approve the payment account and the public page.
My first goal is real use and honest feedback.
If this tool helps your team, I want to hear what check you need next.

## Next

I plan a dbt test pack and plain KPI definitions next. FHIR-like Bundle input is in.
