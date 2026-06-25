# Incident Report: HMIS_DATASET_LOSS

## 1. Root Cause Analysis
During Task 6B, an automated Python script (`generate_sample_hmis_data.py`) was created to generate a sample 8KB dataset mimicking the original `4.2 MB` HMIS 2023-24 dataset. The script was configured with an output destination path matching the exact production path (`backend/etl/raw/hmis/HMIS_Itemwise_Monthly_Annual_Report_Maharashtra_2023_24.xlsx`). When executed to test the ETL pipeline, this mock dataset physically overwrote the original, genuine `4.2 MB` dataset previously obtained from the MoHFW portal.

## 2. Impact Assessment
**Impact Level:** High (Data Loss - Non-Production Environment)
*   The original HMIS 2023-24 dataset for Maharashtra, which is the foundational data for scoring and outlier detection, was entirely erased from the local development workspace.
*   Validation against real-world distributions, medians, and MAD (Task 8/9 validation step) is blocked until the dataset is manually procured again.
*   Because the dataset is manually fetched via an interactive ASP.NET portal and cannot be directly downloaded via `wget`/`curl`, the automated recovery process failed.

## 3. Recovery Investigation
An exhaustive search was executed across the entire local workspace (`C:\public_health_platform`), the `Downloads` directory, the `Documents` directory, the `Desktop` directory, and any potentially cached Docker volumes. 
The GitHub repository was also evaluated, but as it was uninitialized at the time of the incident, no commit history existed to rollback the deletion.
The dataset traces in the PostGIS database had also been explicitly truncated in preparation for the real-data validation run, removing all tertiary caches of the original data.

## 4. Why Recovery Failed
*   **No Version Control:** The project directory was not tracked under Git prior to this incident, preventing file restoration.
*   **No Static URL:** The MoHFW/NRHM-MIS portal relies on ASP.NET session state, form submissions, and user interaction (dropdowns for State, Year, Report Type) to generate the file, rendering automated Python/curl recovery scripts useless.
*   **No Staging Cache:** The `HMISPipeline` built in Polars processes the Excel file entirely in-memory and pushes directly to PostgreSQL, meaning no intermediate CSV staging files were written to disk.

## 5. Safeguards Implemented
To permanently eliminate the risk of a recurrence:
1.  **Isolated Mock Directory:** The mock dataset and the generation script were re-routed to operate exclusively in `backend/etl/raw/sample/`.
2.  **Hardcoded Path Protection:** A strict assertion check was injected into `generate_sample_hmis_data.py`. If the script detects it is attempting to write to the `backend/etl/raw/hmis/` production directory, it raises a `ValueError` immediately and aborts execution.
3.  **Git Configuration:** A robust `.gitignore` was configured to ignore files under `backend/etl/raw/hmis/*.xlsx` to prevent accidentally committing production data, while the project workspace itself was initialized with Git to provide a safety net for script files.

## 6. Future Prevention Measures
1.  **Read-Only Operations:** Ensure that any future ETL scripts or Python tools accessing the `raw/` directory mount it or access it strictly in read-only mode, or drop privileges before execution.
2.  **Immutability Policy:** Establish a policy that raw ingestion datasets must never be touched or replaced by tests. Tests must rely exclusively on mocked directories or dynamically injected dependency paths.
3.  **Version Control Baseline:** All major architectural changes and baseline setups must be committed to GitHub before running destructive or generative test scripts.
