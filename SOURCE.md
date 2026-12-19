# Source and sampling

Clore, J., Cios, K., DeShazo, J., & Strack, B. (2014). [Diabetes 130-US Hospitals for Years 1999–2008](https://doi.org/10.24432/C5230J). UCI Machine Learning Repository. Licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). The study sample is an adaptation. No endorsement is implied.

* [Source page and data dictionary](https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999-2008)
* [Original ZIP](https://archive.ics.uci.edu/static/public/296/diabetes+130-us+hospitals+for+years+1999-2008.zip), SHA-256 `f82ac129da2ddd2299391ff6fbae3a6a58b3edcf59ac9d7bd480c00fe453112a`
* Included `uci_5000.csv`, SHA-256 `706718c72d914a67564c9748695765351ab9243f74407807dbb7ca4e9a209a4a`

The original diabetic_data.csv contains 101,766 inpatient encounters and 50 columns. sample_uci.py ranks rows by SHA-256 of the text KDD42- followed by the original encounter ID, sorts in ascending order and retains the first 5,000. The selection ignores readmission status. It retains 14 columns, replaces encounter and patient IDs with local numbers, preserves repeated-patient groups and omits race, gender, source patient numbers and detailed diagnosis codes. Use the sample only for coursework. Do not attempt re-identification or upload private records.

The study marks 2,461 unknown medical specialties as Unknown and keeps the raw extract intact. No predictive input or outcome is missing in this sample. The outcome is early if readmitted equals <30. Both >30 and NO form the negative class. Patients with repeated visits count once per visit. No discharge-disposition exclusion was made. Some records can therefore concern stays without a subsequent opportunity for readmission. The exercise describes the recorded labels and is unsuitable for patient-level decisions.

## Reproduce the sample if needed

The CSV is already supplied. To rebuild it, save the original ZIP as uci.zip beside run.py. From the project folder on macOS, use `.venv/bin/python sample_uci.py uci.zip`, then `.venv/bin/python run.py --check`. The sampler verifies the original archive hash before writing the CSV. The ZIP remains local.
