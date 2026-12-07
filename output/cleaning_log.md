# Cleaning log

[step 1 exempt_to_numeric] 14 columns containing Exempt: new column <column>_num holds the number, Exempt and blank set missing (debt_to_income_ratio brackets are not numbers, so also missing), original columns kept, of 179193 rows: loan_to_value_ratio (Exempt 6469, blank 62569; rows affected 69038); interest_rate (Exempt 6470, blank 49540; rows affected 56010); rate_spread (Exempt 6470, blank 78915; rows affected 85385); total_loan_costs (Exempt 6470, blank 71272; rows affected 77742); total_points_and_fees (Exempt 6470, blank 172420; rows affected 178890); origination_charges (Exempt 6470, blank 70967; rows affected 77437); discount_points (Exempt 6470, blank 129710; rows affected 136180); lender_credits (Exempt 6470, blank 136641; rows affected 143111); loan_term (Exempt 6470, blank 1202; rows affected 7672); prepayment_penalty_term (Exempt 6472, blank 170291; rows affected 176763); intro_rate_period (Exempt 6469, blank 149686; rows affected 156155); property_value (Exempt 6470, blank 38863; rows affected 45333); multifamily_affordable_units (Exempt 6467, blank 172365; rows affected 178832); debt_to_income_ratio (Exempt 6467, blank 62593, brackets 66787; rows affected 135847)
[step 2 age_codes] applicant_age and co-applicant_age: new columns keep the brackets as text and set the codes 8888 and 9999 missing, original columns kept, of 179193 rows: applicant_age -> applicant_age_clean (8888 23702, 9999 0; rows affected 23702); co-applicant_age -> co_applicant_age_clean (8888 17514, 9999 85942; rows affected 103456)
[step 3 dti_bucket] debt_to_income_ratio: new column dti_bucket keeps the published brackets, groups the whole numbers 36-49 (43346) into '36%-49%', sets Exempt (6467) and blank (62593) missing; rows affected 112406 of 179193
[step 4 code_labels] 7 code fields in hmda_codes.csv: new column <field>_label next to each code column, original columns kept, of 179193 rows: loan_type -> loan_type_label (rows affected 179193, codes with no label 0); loan_purpose -> loan_purpose_label (rows affected 179193, codes with no label 0); action_taken -> action_taken_label (rows affected 179193, codes with no label 0); lien_status -> lien_status_label (rows affected 179193, codes with no label 0); occupancy_type -> occupancy_type_label (rows affected 179193, codes with no label 0); purchaser_type -> purchaser_type_label (rows affected 179193, codes with no label 0); denial_reason-1 -> denial_reason-1_label (rows affected 179193, codes with no label 0)
[step 5 lender] lei: new column lender holds each lender's most recent name from the filers file; 90 lenders have more than one name; 0 rows got no name; rows affected 179193 of 179193
[step 6 income_dollars] income: new column income_dollars = income x 1000; blank (28871) stays missing; 1457 zero or negative incomes kept as shown; rows affected 150322 of 179193

<!-- prep_noaa_temp start -->
[step 7 noaa_months] NOAA monthly temperature text -> new columns <month>_f (deg F); code -99.90 (not available) set missing: 6284 values, all in months not yet observed in 2026; originals kept; rows affected 3142 of 413364
[filter noaa_years] keep years 2015-2024: rows before 413364, after 31420
[step 8 noaa_state] noaa_state (NOAA alphabetical 01-50) -> new column census_state via state names in the NOAA readme and the Census population file (50 of 50 matched); GEOID = census_state + county3, and DC (NOAA files it as Maryland county 511 -> 24511) set to 11001 (10 rows); rows affected 31420 of 31420
[aggregate noaa_county] county-year rows 31420 -> 3142 counties; temp_f_2015_2024 = mean of the 120 monthly averages (every county has 120-120 months)
<!-- prep_noaa_temp end -->

<!-- prep_cbp_finance start -->
[step 9 cbp_geoid] new column GEOID = fipstate + fipscty (text, leading zeros kept); rows affected 1100961 of 1100961
[filter cbp_statewide] drop fipscty 999 (statewide, no county): rows before 1100961, after 1090436
[filter cbp_naics] keep naics '------' (all industries): rows before 1090436, after 3142; keep naics '52----' (finance & insurance): rows before 1090436, after 3022
[step 10 cbp_finance_zero] finance_est: counties CBP covers but with no NAICS 52 row set to 0 (no finance businesses); rows affected 120 of 3142
<!-- prep_cbp_finance end -->

<!-- build_factor_table start -->
[step 11 job_growth] new column job_growth_pct = (Employed_2023 / Employed_2018 - 1) x 100; originals kept; rows affected 3210 of 3222 (blank where either year is blank)
[step 12 dom_mig_rate] new column dom_mig_per_1k = DOMESTICMIG2024 / POPESTIMATE2024 x 1000; originals kept; rows affected 3144 of 3222 (blank for the 78 PR rows with no population)
[step 13 fema_recode] new column GEOID_2024: 3 renamed county codes translated to the 2024 code (46113->46102, 02270->02158, 51515->51019); original GEOID kept; rows affected 9 of 18049
[step 14 fema_zero] fema_disasters: counties with no county-level non-COVID declaration Jan 2015-Oct 2026 set to 0, rows affected 290 of 3222; the 9 CT planning regions left blank (FEMA uses the old CT counties)
[step 15 finance_rate] new column finance_per_10k = finance_est / POPESTIMATE2024 x 10,000; originals kept; rows affected 3142 of 3222
<!-- build_factor_table end -->
