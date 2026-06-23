# Maharashtra Public Health Observatory: Data Dictionary & Metric Standards

This document establishes the canonical naming standards, data structures, and validation rules for all datasets ingested into the Maharashtra Public Health Observatory. All ETL scripts and API models must adhere strictly to these definitions.

---

## 1. Metric Naming Convention

To prevent name collisions, clarify data provenance, and ensure consistency across the Entity-Attribute-Value (EAV) structure in `health_metrics.metric_name`, all metric keys must use lower snake_case and follow this strict format:

`[category]_[indicator_name]_[unit_suffix]`

### 1.1 Category Namespace
- `demographic`: Basic population, land area, and urbanization metrics.
- `infra`: Raw, unscaled infrastructure counts (e.g., facilities, beds, staff counts).
- `density`: Normalized infrastructure density per unit of population.
- `delivery`: Public health delivery and service utilization rates (e.g., vaccination coverage, ANC visits).
- `outcome`: Clinical health outcomes and nutritional status markers (e.g., mortality rates, stunting).

### 1.2 Unit Suffixes
- `_count`: Raw integer count of physical entities (hospitals, people, beds).
- `_pct`: Percentage rate scaled from `0.0` to `100.0`.
- `_per_lakh`: Density rate normalized per 100,000 population.
- `_rate`: Statistical rate per 1,000 live births.
- `_sq_km`: Measurements of area in square kilometers.
- `_ratio`: Simple proportion or pressure indicator (e.g., people per bed).

---

## 2. District Name Normalization Standard

District name normalization is the primary source of ingestion errors because administrative names vary across systems. Maharashtra officially has **36 districts**. 

### 2.1 Renaming Mapping (Official Government Changes)
Older datasets (Census 2011, early HMIS) use old colonial names. During ETL, these must be mapped dynamically to the new canonical names:

| Canonical Name | Historical / Alternative Spellings (ETL Aliases) |
| :--- | :--- |
| **Ahilyanagar** | `Ahmednagar`, `Ahmed Nagar`, `Ahmadnagar` |
| **Chhatrapati Sambhajinagar** | `Aurangabad`, `Chhatrapati Sambhaji Nagar`, `Chatrapati Sambhajinagar` |
| **Dharashiv** | `Osmanabad`, `Dharashiva` |

### 2.2 General Spelling Normalization
Standardize these commonly misspelled districts:
- `Mumbai` $\rightarrow$ Map to `Mumbai City` or `Mumbai Suburban` depending on census code
- `Buldana` $\rightarrow$ `Buldhana`
- `Gondiya` $\rightarrow$ `Gondia`
- `Nasik` $\rightarrow$ `Nashik`
- `Bhir` or `Bid` $\rightarrow$ `Beed`

### 2.3 Master Canonical District List
The `districts` table master reference contains exactly 36 records:
1. `Ahilyanagar`
2. `Akola`
3. `Amravati`
4. `Beed`
5. `Bhandara`
6. `Buldhana`
7. `Chandrapur`
8. `Chhatrapati Sambhajinagar`
9. `Dharashiv`
10. `Dhule`
11. `Gadchiroli`
12. `Gondia`
13. `Hingoli`
14. `Jalgaon`
15. `Jalna`
16. `Kolhapur`
17. `Latur`
18. `Mumbai City`
19. `Mumbai Suburban`
20. `Nagpur`
21. `Nanded`
22. `Nandurbar`
23. `Nashik`
24. `Palghar` *(Note: Split from Thane in 2014; Census 2011 data must be handled accordingly)*
25. `Parbhani`
26. `Pune`
27. `Raigad`
28. `Ratnagiri`
29. `Sangli`
30. `Satara`
31. `Sindhudurg`
32. `Solapur`
33. `Thane`
34. `Wardha`
35. `Washim`
36. `Yavatmal`

---

## 3. Canonical Metric Definitions

### 3.1 Demographic Metrics
*Primary Source: Census 2011 & Registrar General of India (RGI) Projections*

| Metric Key Name | Display Name | Unit | Source | Description & Caveats |
| :--- | :--- | :--- | :--- | :--- |
| `demographic_population_total_count` | Total Population | Count | Census | Absolute population count of the district. Used as denominator for density calculations. |
| `demographic_population_urban_count` | Urban Population | Count | Census | Population residing in municipal corporation, council, and cantonment areas. |
| `demographic_population_rural_count` | Rural Population | Count | Census | Population residing in villages and Gram Panchayat areas. |
| `demographic_area_sq_km` | Geographical Area | Square Km | Census | Total geographical area. High variance in survey methods. |
| `demographic_population_density_per_sq_km` | Population Density | Ratio | Census | Calculated as total population divided by area. |

### 3.2 Raw Infrastructure Metrics
*Primary Source: Rural Health Statistics (RHS) & State Health Reports*

| Metric Key Name | Display Name | Unit | Source | Description & Caveats |
| :--- | :--- | :--- | :--- | :--- |
| `infra_sub_center_count` | Sub-Centres | Count | RHS | The most peripheral health facility tier. Primary point of contact for immunization and ANC. |
| `infra_phc_count` | Primary Health Centres | Count | RHS | First referral unit staffed by a Medical Officer. |
| `infra_chc_count` | Community Health Centres | Count | RHS | Block-level hospital providing specialist medical care. |
| `infra_sub_district_hospital_count` | Sub-District Hospitals | Count | RHS | Secondary level hospitals (SDH) acting as larger referral centers. |
| `infra_district_hospital_count` | District Hospitals | Count | RHS | Apex tertiary facility in the district. |
| `infra_public_bed_count` | Total Public Beds | Count | RHS | Combined inpatient bed capacity across DH, SDH, CHC, and PHC. |
| `infra_doctor_phc_count` | Doctors in Position at PHCs | Count | RHS | Number of MBBS/AYUSH doctors actively employed at PHCs. |
| `infra_specialist_chc_count` | CHC Specialists in Position | Count | RHS | Specialist doctors (Surgeons, Obstetricians, Physicians, Pediatricians) at CHCs. |

### 3.3 Scoring Input Components (Derived Infrastructure Metrics)
These five standardized metrics are the raw components calculated for the **Infrastructure Access Proxy Score**.

| Metric Key Name | Display Name | Formula / Derivation | Unit | Goal |
| :--- | :--- | :--- | :--- | :--- |
| `density_hospital_per_lakh` | Hospital Density | `(infra_district_hospital_count + infra_sub_district_hospital_count) * 100000 / demographic_population_total_count` | Rate per lakh | Maximize |
| `density_phc_per_lakh` | PHC Density | `infra_phc_count * 100000 / demographic_population_total_count` | Rate per lakh | Maximize |
| `density_chc_per_lakh` | CHC Density | `infra_chc_count * 100000 / demographic_population_total_count` | Rate per lakh | Maximize |
| `density_bed_per_lakh` | Bed Density | `infra_public_bed_count * 100000 / demographic_population_total_count` | Rate per lakh | Maximize |
| `density_population_per_facility_ratio` | Population Pressure | `demographic_population_total_count / (infra_sub_center_count + infra_phc_count + infra_chc_count + infra_sub_district_hospital_count + infra_district_hospital_count)` | People per facility | Minimize |

### 3.4 Service Delivery Metrics
*Primary Source: Health Management Information System (HMIS) Monthly/Annual Reports*

| Metric Key Name | Display Name | Unit | Source | Description & Caveats |
| :--- | :--- | :--- | :--- | :--- |
| `delivery_anc_4_or_more_visits_pct` | ANC 4+ Visits Coverage | % | HMIS | Pregnant women who had at least 4 Antenatal Care checks. Denominator is registered pregnancies. |
| `delivery_institutional_deliveries_pct` | Institutional Delivery Rate | % | HMIS | Deliveries occurring in public or private facilities. Under-reports home births. |
| `delivery_full_immunization_pct` | Full Immunization Coverage | % | HMIS | Children (9-11 months) receiving BCG, Measles, and 3 doses of OPV & DPT/Pentavalent. |
| `delivery_c_section_pct` | Caesarean Section Rate | % | HMIS | Deliveries by C-Section. High rates in urban private hospitals mask rural public deficits. |
| `delivery_hepb_birth_dose_pct` | Hepatitis B Birth Dose | % | HMIS | Newborns vaccinated within 24 hours of birth. High data discrepancies in rural sub-centres. |

### 3.5 Health Outcome Metrics (Outlier Comparison Dataset)
*Primary Source: National Family Health Survey (NFHS-5, 2019-20)*

| Metric Key Name | Display Name | Unit | Source | Description & Caveats |
| :--- | :--- | :--- | :--- | :--- |
| `outcome_infant_mortality_rate` | Infant Mortality Rate (IMR) | Per 1k | NFHS-5 | Deaths under 1 year of age per 1,000 live births. Survey-based estimate, has wide confidence intervals. |
| `outcome_under_5_mortality_rate` | Under-5 Mortality Rate | Per 1k | NFHS-5 | Deaths under 5 years of age per 1,000 live births. |
| `outcome_stunting_under_5_pct` | Under-5 Stunting Rate | % | NFHS-5 | Percentage of children under 5 whose height-for-age is < -2 SD. Indicates chronic malnutrition. |
| `outcome_wasting_under_5_pct` | Under-5 Wasting Rate | % | NFHS-5 | Percentage of children under 5 whose weight-for-height is < -2 SD. Indicates acute malnutrition. |
| `outcome_anemia_pregnant_women_pct` | Anemia in Pregnant Women | % | NFHS-5 | Pregnant women (15-49 years) with hemoglobin < 11.0 g/dL. High prevalence across all income segments. |
| `outcome_neonatal_mortality_rate` | Neonatal Mortality Rate | Per 1k | NFHS-5 | Deaths under 28 days of age per 1,000 live births. Reflects quality of immediate postnatal care. |

---

## 4. Ingestion & Quality Checks (Data Quality Badges)

To maintain a high-trust database, every ETL load must populate the `data_quality_log` based on the following automated tests:

1. **Range Validation**:
   - Percentages (`_pct`) must fall between `0.0` and `100.0`.
   - Confidence scores (`confidence_score`) must fall between `0.0` and `1.0`.
   - Infant mortality rates (`_rate`) must fall between `0` and `150`.
2. **Completeness Check**:
   - A dataset is flagged as `error` if its completeness falls below `80%` of district reporting.
3. **Outlier Boundaries**:
   - Derived scores and raw indices must trigger warning flags if they exceed $\pm 3$ standard deviations from the state-wide average.
