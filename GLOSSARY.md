# Glossary

Every term, abbreviation and data column used in the project, in plain language. The same file is in the project wiki (Obsidian vault, `Semester Project/wiki/glossary.md`), so update both when a term is added. Column definitions are taken from the official CMS data dictionary (https://data.cms.gov/resources/medicare-physician-other-practitioners-by-provider-data-dictionary) and the OIG LEIE file, checked 2026-09-30.

**Contents:** 1 US healthcare and Medicare · 2 Exclusions and fraud · 3 Data and files · 4 Project and method terms · 5 CMS columns · 6 LEIE columns

---

## 1. US healthcare and Medicare

| Term | Meaning |
|---|---|
| **Medicare** | US federal health insurance for people aged 65+, and for some younger people with disabilities or end-stage kidney disease. Run by CMS. |
| **Medicaid** | A separate program for people with low income, run by the states with federal money. Not in our data. |
| **CMS** | Centers for Medicare & Medicaid Services: the federal agency that runs Medicare and Medicaid and publishes our billing data. |
| **HHS** | US Department of Health and Human Services, the ministry that CMS and OIG belong to. |
| **OIG** | HHS Office of Inspector General: the watchdog that investigates fraud, waste and abuse in HHS programs, and publishes the exclusion list (LEIE). |
| **Part A** | Medicare hospital insurance (inpatient stays, nursing facilities). Not in our data. |
| **Part B** | Medicare medical insurance: doctor visits, outpatient care, tests, therapy, some drugs given in the office. **Our features come from Part B claims.** |
| **Part C / Medicare Advantage (MA)** | Medicare delivered by private insurance plans instead of the government. Now roughly half of all Medicare patients. **MA patients are not in our data.** |
| **Part D** | Medicare prescription-drug coverage. A separate CMS dataset (a stretch goal). |
| **Fee-for-service (FFS)** | "Traditional" Medicare: the provider bills Medicare for each service and is paid per service. Our data covers FFS only. |
| **Beneficiary (bene)** | A patient covered by Medicare. |
| **Provider** | Whoever bills Medicare for a service: an individual (doctor, nurse practitioner, physiotherapist…) or an organisation (clinic, lab, ambulance company). |
| **Rendering provider** | The provider who actually performed the service (`Rndrng_` in the column names). |
| **Entity type** | `I` = individual, `O` = organisation (from NPPES). About 5-6% of providers in our files are organisations. |
| **Claim / line item** | A bill sent to Medicare; each service on it is a line item. |
| **Submitted charge** | What the provider asked for. Often much higher than what Medicare pays. |
| **Allowed amount** | What Medicare accepts as the price: Medicare's payment plus the patient's deductible and coinsurance, plus anything a third party pays. |
| **Medicare payment** | What Medicare actually paid, after deductible and coinsurance. |
| **Standardized payment** | Medicare payment with geographic price differences removed, so providers in expensive and cheap regions can be compared. |
| **Deductible / coinsurance** | The patient's own share of the cost. |
| **Accepts assignment / participating** | The provider agrees to take Medicare's allowed amount as full payment (`Rndrng_Prvdr_Mdcr_Prtcptg_Ind = Y`). |
| **HCPCS** | Healthcare Common Procedure Coding System: the codes for services on a claim. Level I are the CPT codes (procedures, visits); Level II covers supplies, drugs, ambulances and so on. |
| **CPT** | Current Procedural Terminology, the procedure codes inside HCPCS Level I. |
| **ASP** | Average Sales Price. CMS's list of Part B drugs; Medicare pays roughly 106% of ASP. In our data, "drug services" = HCPCS codes on the ASP list, "medical services" = everything else. |
| **DMEPOS** | Durable Medical Equipment, Prosthetics, Orthotics and Supplies (wheelchairs, oxygen, braces…). Processed separately and **not in our data**. |
| **MAC** | Medicare Administrative Contractor: private companies that process Medicare claims for a region. |
| **Place of service** | Facility (hospital, ambulatory surgical center) vs non-facility (office). Paid differently. |
| **Specialty / provider type** | The provider's field (Internal Medicine, Physical Therapist, Ambulance Service Provider…). In our file, the specialty with the most services on their claims (`Rndrng_Prvdr_Type`). |
| **HCC risk score** | Hierarchical Condition Category score: how sick (and so how costly) a provider's patients are expected to be, from age, sex, Medicaid status, disability and diagnoses. Higher = sicker patients. |
| **Dual eligible** | A patient with both Medicare and Medicaid, usually poorer and sicker. |
| **Chronic conditions (CCW)** | Share of a provider's patients with each of 25 conditions (diabetes, depression…), from the CMS Chronic Conditions Data Warehouse. **Only in files from 2017 onwards.** V1 = old algorithm, V2 = algorithm revised in 2020. |
| **NPI** | National Provider Identifier: the **unique 10-digit ID number** every US healthcare provider must use on claims (required since 2007-08). Permanent, carries no information about the provider (the last digit is only a check digit). Type 1 = individuals, Type 2 = organisations. **Our join key between billing data and the exclusion list.** |
| **NPPES** | National Plan and Provider Enumeration System: the CMS registry that issues NPIs and holds each provider's name, address and entity type. CMS copies these into our file at the end of the year after the billing year. |
| **UPIN** | Unique Physician Identification Number: the old Medicare ID that the NPI replaced. Only 7% of LEIE rows have one. |
| **RUCA** | Rural-Urban Commuting Area code, by ZIP code (USDA 2010): 1 = city core up to 10 = rural. |
| **FIPS code** | Standard US numeric code for a state (e.g. 06 = California). |

## 2. Exclusions and fraud

| Term | Meaning |
|---|---|
| **Exclusion** | An OIG decision that a provider may not be paid by any federal health program (Medicare, Medicaid…) for anything they provide, order or prescribe. Employers who hire an excluded person can be fined. |
| **LEIE** | List of Excluded Individuals/Entities: OIG's list of everyone currently excluded. `UPDATED.csv` is the full list, replaced monthly. **Our labels come from it.** |
| **Exclusion type / authority** | The legal basis for the exclusion: a section of the Social Security Act, stored as a code in `EXCLTYPE`. |
| **Section 1128(a)** | **Mandatory** exclusion (at least 5 years), e.g. after a conviction for Medicare/Medicaid fraud or patient abuse. |
| **Section 1128(b)** | **Permissive** exclusion (OIG may exclude), e.g. after a licence revocation or for excessive or unnecessary services. |
| **Section 1128A** | The Civil Monetary Penalties Law (fines). Code `1128Aa` in the LEIE. |
| **CMP** | Civil monetary penalty, a fine. |
| **Reinstatement** | When an excluded provider is allowed back. Not automatic, the provider must apply. **Reinstated providers are removed from `UPDATED.csv`**, and OIG keeps only 12 months of monthly change files, so we can't see them. |
| **Waiver** | A rare exception: OIG lets a specific program (usually a state's) keep paying an excluded provider, e.g. when they are the only provider in the area (`WAIVERDATE`, `WVRSTATE`; 2 rows in our snapshot). |
| **Monthly supplements** | OIG's monthly files of new exclusions and reinstatements. Only the last 12 months are archived. |
| **Common fraud schemes** | Billing for services not provided; upcoding (billing a more expensive code than what was done); unbundling (billing parts separately to get more); medically unnecessary services; kickbacks (paying for referrals). |

**Exclusion codes** (descriptions from OIG's exclusion authorities page; the notebook's starting `FRAUD_TYPES` is marked ✱, and it is Theodor's decision):

| Code | Meaning |
|---|---|
| 1128a1 ✱ | Conviction of program-related crimes (mandatory) |
| 1128a2 | Conviction relating to patient abuse or neglect (mandatory) |
| 1128a3 ✱ | Felony conviction relating to health care fraud (mandatory) |
| 1128a4 | Felony conviction relating to a controlled substance (mandatory) |
| 1128b1 ✱ | Misdemeanor health care fraud, or fraud in non-health-care programs |
| 1128b2 | Obstruction of an investigation or audit |
| 1128b3 | Misdemeanor conviction relating to a controlled substance |
| 1128b4 | Licence revocation, suspension or surrender (the largest code) |
| 1128b5 | Exclusion or suspension under a federal or state health program |
| 1128b6 ✱ | Excessive charges, unnecessary or substandard services |
| 1128b7 ✱ | Fraud, kickbacks and other prohibited activities |
| 1128b8 | Entity controlled by a sanctioned individual |
| 1128b11 | Failure to disclose or supply information ((b)(9)-(11), grouped on OIG's page) |
| 1128b12 | Failure to grant immediate access |
| 1128b14 | Default on health education loan or scholarship obligations |
| 1128b15 | Individual controlling a sanctioned entity |
| 1128b16 ✱ | False statement or misrepresentation of a material fact |
| 1128Aa ✱ | Not on OIG's page. Section 1128A is the Civil Monetary Penalties Law |
| 1156 | Quality improvement organisation findings: services not medically necessary or below professional standards |
| 1160, BRCH SA, BRCH CIA | Not on OIG's page. BRCH = breach of a settlement agreement / Corporate Integrity Agreement (from the code names) |

## 3. Data and files

| Term | Meaning |
|---|---|
| **PUF** | Public Use File: a CMS dataset anyone may download. |
| **"by Provider" file** | The CMS Part B summary with **one row per NPI per year**: totals of services, patients and payments, and patient mix. |
| **Billing year / reporting year** | The calendar year the services were provided (2013-2023 in our files). |
| **Suppression** | CMS leaves out anything based on fewer than 11 patients, to protect patient privacy. Providers with ≤10 Medicare patients are not in the file at all; small sub-groups show as empty. `*` = suppressed (<11 patients), `#` = suppressed so the hidden value can't be worked out by subtraction ("counter-suppression"). Chronic-condition shares are capped ("top-coded") at 75%. |
| **Re-release** | CMS re-published 2013-2022 in November 2025 (file names `MUP_PHY_R25_…`). We use these versions. |
| **CMS catalog (`data.json`)** | CMS's machine-readable list of all its datasets and download links. Our download URLs come from it. |
| **CMS data API** | A web interface for querying CMS datasets row by row. Notebook 01 used it to find which excluded NPIs billed in each year. |
| **CSV** | Plain text table, comma-separated. The format CMS and OIG publish. |
| **Parquet** | A compressed, column-based file format that loads much faster than CSV. Our copies are in `data/processed/`. |
| **SHA-256** | A fingerprint of a file's exact bytes. If one byte changes, the fingerprint changes. Used to prove we use the same files every time. |
| **Provenance / `.meta.json`** | The record of where a file came from: URL, download time, size, SHA-256, the server's Last-Modified date. |
| **Snapshot** | The LEIE as downloaded on 2026-09-24 (OIG version 2026-09-10). Frozen, so results are reproducible. |

## 4. Project and method terms

| Term | Meaning |
|---|---|
| **Provider-year** | One row: one provider (NPI) in one billing year. Our unit of prediction. |
| **Panel** | The table of all provider-years 2013-2022 with features and labels (built in notebook 02: 10,972,714 rows). |
| **Positive / label** | A provider-year is positive if the provider billed in year *t* and was first excluded, for a reason in `FRAUD_TYPES`, in years *t*+1 to *t*+3. |
| **`FRAUD_TYPES`** | The set of exclusion codes counted as fraud (see section 2). Theodor's decision. |
| **Follow-up window** | How many years after the billing year an exclusion still counts (default 3). |
| **Base rate** | Share of positives, about 1 in 8,000 provider-years (varies by year). A model guessing at random finds positives at this rate. |
| **Peer percentile** | Where a provider ranks among others of the same specialty in the same year (e.g. top 1% on payment per patient). The domain baseline. |
| **Leakage** | When information the model couldn't have had at prediction time sneaks into training (e.g. future billing, or the exclusion itself). Makes results look too good. |
| **Positive-unlabelled (PU)** | "Not excluded" doesn't mean "honest": some negatives are undetected fraud. Labels are positives and unknowns, not positives and negatives. |
| **Rolling origin** | A time-based validation: train on earlier years, test on a later year, and repeat for several test years. |
| **Label gap** | Years left out between training and test years, so training labels are complete at the time we'd make the prediction (decided: 3, equal to the window, so no exclusion counts in both training and test). |
| **Dev folds** | The test years used while building and tuning models (decided: 2018-2020). |
| **Paired bootstrap** | Every method is scored on the same resampled data in each replicate, so the uncertainty of the *difference* between two methods is measured directly (much tighter than comparing two separate intervals). |
| **Year-over-year change** | A feature comparing a provider's billing in year t with their own billing in year t-1 (e.g. change in log patients). Missing if they did not bill in t-1. |
| **Expanding window** | Every fold trains on all years from 2013 up to the gap, so the training set grows from fold to fold (instead of a fixed number of recent years). |
| **Lockbox** | The final test years (decided: 2021-2022), opened **once** after the model freeze. Gives an honest estimate of performance on unseen years. |
| **Model freeze** | 1 Nov: no new models or features after this date. |
| **Audit capacity k** | How many providers investigators could look at per year. We judge the model on its top-k list. |
| **Precision@k** | Of the k highest-ranked providers, the share who are positive. |
| **Recall@k** | Of all positives, the share found in the top k. |
| **Lift** | Precision@k divided by the base rate: how many times better than random. |
| **PR-AUC / average precision** | Area under the precision-recall curve. The main metric for rare positives; a random model scores about the base rate. |
| **ROC-AUC** | Area under the ROC curve. Looks optimistic when positives are very rare, so it's only a secondary metric here. |
| **Calibration** | Whether predicted probabilities match reality (of providers given 1%, do about 1% turn out positive?). |
| **Bootstrap confidence interval** | Uncertainty of a metric, found by recomputing it on many resamples of the test set. |
| **Class weights** | Making mistakes on rare positives count more during training. |
| **Negative subsampling** | Training on all positives but only a random part of the negatives. Training only; evaluation always uses the full years. Distorts predicted probabilities unless corrected. |
| **Error slice** | A sub-group (specialty, state, rural/urban, individual vs organisation) where we check whether the model does worse. Note: **the CMS file has no provider sex column.** |

## 5. CMS Part B by provider: columns

Names follow a pattern: `Rndrng_` = the rendering provider, `Tot_` = all services, `Drug_` = drug services (ASP list), `Med_` = medical services (everything else), `Bene_` = the provider's patients, `_Cnt` = count, `_Pct` = percent, `_Amt` / `Chrg` = dollars. 81 columns in 2017-2023, 56 in 2013-2016 (no chronic conditions).

**Provider** (from NPPES)

| Column | Meaning |
|---|---|
| `Rndrng_NPI` | The provider's NPI (text, 10 digits). One row per NPI. |
| `Rndrng_Prvdr_Last_Org_Name`, `_First_Name`, `_MI` | Last name (or organisation name), first name, middle initial. Personal data: not needed for modelling. |
| `Rndrng_Prvdr_Crdntls` | Credentials as written by the provider (MD, DO, PT, NP…). Free text. |
| `Rndrng_Prvdr_Ent_Cd` | Entity type: I = individual, O = organisation. |
| `Rndrng_Prvdr_St1`, `_St2`, `_City` | Street address and city. Personal data: not needed for modelling. |
| `Rndrng_Prvdr_State_Abrvtn`, `_State_FIPS` | State (postal abbreviation, FIPS code). |
| `Rndrng_Prvdr_Zip5` | ZIP code (text). |
| `Rndrng_Prvdr_RUCA`, `_RUCA_Desc` | Rural-urban code of the ZIP, and its description. |
| `Rndrng_Prvdr_Cntry` | Country (US, or a foreign country for state `ZZ`). |
| `Rndrng_Prvdr_Type` | Specialty with the most services on the provider's claims. |
| `Rndrng_Prvdr_Mdcr_Prtcptg_Ind` | Y if the provider participates in Medicare / accepts assignment on at least one claim. |

**Totals, drug services and medical services** (same seven measures for `Tot_`, `Drug_`, `Med_`)

| Column | Meaning |
|---|---|
| `Tot_HCPCS_Cds`, `Drug_Tot_HCPCS_Cds`, `Med_Tot_HCPCS_Cds` | Number of distinct service codes billed. |
| `Tot_Benes`, `Drug_Tot_Benes`, `Med_Tot_Benes` | Number of distinct Medicare patients. |
| `Tot_Srvcs`, `Drug_Tot_Srvcs`, `Med_Tot_Srvcs` | Number of services. |
| `Tot_Sbmtd_Chrg`, `Drug_Sbmtd_Chrg`, `Med_Sbmtd_Chrg` | Submitted charges ($). |
| `Tot_Mdcr_Alowd_Amt`, `Drug_…`, `Med_…` | Medicare allowed amount ($). |
| `Tot_Mdcr_Pymt_Amt`, `Drug_…`, `Med_…` | Medicare payment ($). |
| `Tot_Mdcr_Stdzd_Amt`, `Drug_…`, `Med_…` | Standardized Medicare payment ($, geography removed). |
| `Drug_Sprsn_Ind`, `Med_Sprsn_Ind` | `*` = suppressed (<11 patients), `#` = counter-suppressed, empty = shown. |

**Patients of the provider** (`Bene_`)

| Column | Meaning |
|---|---|
| `Bene_Avg_Age` | Average patient age. |
| `Bene_Age_LT_65_Cnt`, `_65_74_`, `_75_84_`, `_GT_84_Cnt` | Patients under 65 (disabled), 65-74, 75-84, over 84. |
| `Bene_Feml_Cnt`, `Bene_Male_Cnt` | Female and male **patients** (not the provider's sex). |
| `Bene_Race_Wht_Cnt`, `_Black_`, `_API_`, `_Hspnc_`, `_NatInd_`, `_Othr_Cnt` | Patients by race/ethnicity (white, Black, Asian/Pacific Islander, Hispanic, American Indian/Alaska Native, other). Often suppressed (70-82% missing). |
| `Bene_Dual_Cnt`, `Bene_Ndual_Cnt` | Patients with Medicare + Medicaid, and Medicare only. |
| `Bene_CC_BH_…_Pct` | % of patients with a behavioural-health condition: ADHD, alcohol/drug use, tobacco, Alzheimer's/dementia, anxiety, bipolar, depression/mood, major depression, personality disorder, PTSD, schizophrenia. 2017 onwards. |
| `Bene_CC_PH_…_Pct` | % of patients with a physical condition: asthma, atrial fibrillation, cancer (6 types), chronic kidney disease, COPD, diabetes, heart failure, hyperlipidemia, hypertension, ischemic heart disease, osteoporosis, Parkinson's, arthritis, stroke. 2017 onwards. |
| `Bene_Avg_Risk_Scre` | Average HCC risk score of the patients. |

## 6. LEIE (`UPDATED.csv`): columns

| Column | Meaning |
|---|---|
| `LASTNAME`, `FIRSTNAME`, `MIDNAME` | Name of an excluded individual. Personal data: never shown. |
| `BUSNAME` | Name of an excluded business (about 3,500 of 84,001 rows are businesses). |
| `GENERAL` | Broad category, e.g. "IND- LIC HC SERV PRO" (individual licensed health care professional), "NURSING PROFESSION", "PHYSICIAN (MD, DO)", "PHARMACY". |
| `SPECIALTY` | More specific role, e.g. "NURSE/NURSES AIDE", "CHIROPRACTIC". |
| `UPIN` | Old physician ID, mostly empty. |
| `NPI` | The NPI if known; `0000000000` or empty if not. Only 10.6% of rows have one. |
| `DOB` | Date of birth. Personal data: never shown. |
| `ADDRESS`, `CITY`, `STATE`, `ZIP` | Address at the time of exclusion. |
| `EXCLTYPE` | Exclusion code (section 2). |
| `EXCLDATE` | Exclusion date, `YYYYMMDD`. |
| `REINDATE` | Reinstatement date: always `00000000` in `UPDATED.csv`, since reinstated providers are removed. |
| `WAIVERDATE`, `WVRSTATE` | Date and state of a waiver (almost always empty). |
