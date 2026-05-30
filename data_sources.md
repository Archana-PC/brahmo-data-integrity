# BRAHMO Data Integrity — Clinical Data Sources

This document details the medical guidelines, clinical trials, and healthcare regulatory standards used to build the seed knowledge graph for Supra Multi-Specialty Hospital's clinical protocols.

---

## 1. Sepsis & Septic Shock Guidelines (ID: N-G01, N-G02, N-G03)

### Clinical Sourcing & Evidence Base
* **Primary Source:** **Surviving Sepsis Campaign (SSC) International Guidelines for Management of Sepsis and Septic Shock (2021 / 2023 update)**.
  * *Organization:* Society of Critical Care Medicine (SCCM) & European Society of Intensive Care Medicine (ESICM).
  * *Reference:* Evans, L., et al. (2021). "Surviving Sepsis Campaign: International Guidelines for Management of Sepsis and Septic Shock 2021." *Intensive Care Medicine*, 47(11), 1181–1247.
* **Sepsis Consensus Definition:** **Sepsis-3 Consensus Definitions (2016)**.
  * *Reference:* Singer, M., et al. (2016). "The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3)." *JAMA*, 315(8), 801-810.

### Clinical Data Mapping
| Knowledge Node ID | Protocol Description | Sourced Standard / Clinical Justification |
|-------------------|----------------------|-------------------------------------------|
| **N-G01** | Lactate measurement within 3 hours | Surviving Sepsis Campaign 1-hour/3-hour bundle guidelines for suspected sepsis. Elevated lactate is a powerful predictor of 30-day mortality. |
| **N-G02** | Fluid resuscitation trigger (30 mL/kg) if lactate > 2.0 mmol/L | Strong recommendation, low-quality evidence in SSC guidelines to start IV crystalloids within the first 3 hours of resuscitation. |
| **N-G03** | Vasopressor trigger (Norepinephrine) if MAP < 65 mmHg | First-line choice vasopressor recommendation in SSC for patients in septic shock who remain hypotensive despite fluid challenge. |

---

## 2. Open Fracture Management Protocols (ID: N-M01 to N-M08)

### Clinical Sourcing & Evidence Base
* **Gustilo-Anderson Classification:** Sourced from Gustilo RB, Anderson JT. "Prevention of infection in the treatment of one thousand and twenty-five open fractures of long bones: retrospective and prospective analyses." *Journal of Bone and Joint Surgery (American Volume)*, 1976;58(4):453-458.
* **Prophylactic Antibiotic Choice & Timelines:** **EAST Practice Management Guidelines for Prophylactic Antibiotic Use in Open Fractures (2011 Update)**.
  * *Organization:* Eastern Association for the Surgery of Trauma (EAST) & American Academy of Orthopaedic Surgeons (AAOS).
  * *Reference:* Hoff, W. S., et al. (2011). "Update to practice management guidelines for prophylactic antibiotic use in open fractures." *Journal of Trauma*, 70(3), 751-754.
* **Soft Tissue Debridement Timelines:** **British Orthopaedic Association Standards for Trauma (BOAST-4) & British Association of Plastic, Reconstructive and Aesthetic Surgeons (BAPRAS) guidelines**.

### Clinical Data Mapping
| Knowledge Node ID | Protocol Description | Sourced Standard / Clinical Justification |
|-------------------|----------------------|-------------------------------------------|
| **N-M01** | IV Antibiotics within 3 hours of open fracture | Class I evidence from EAST guidelines demonstrating a significant increase in infection rate when antibiotic administration is delayed past 3 hours. |
| **N-M02** | Gustilo Type I/II Antibiotic choice (Cefazolin) | EAST/AAOS recommendations for first-generation cephalosporins targeting Gram-positive organisms (Staphylococcus aureus). |
| **N-M03** | Gustilo Type III Antibiotic choice (Add Gentamicin) | EAST Type III recommendations to add an aminoglycoside for Gram-negative coverage due to high-energy contamination. |
| **N-M04** | Anti-Pattern: Cephalosporin monotherapy for Type III | High-energy contaminated wounds show high rates of infection with Gram-negative bacilli when not managed with dual antibiotic therapy. |
| **N-M05 / N-M06**| Debridement within 12-24 hours | Sourced from AAOS standards showing that early surgical debridement decreases deep osteomyelitis risks, particularly within 12 hours for high-energy Type III injuries. |
| **N-M07** | Definitive wound coverage within 7 days | Orthopaedic-Plastic consensus standards (BOAST-4/BAPRAS) stating that early soft-tissue cover within 72 hours to 7 days reduces nosocomial infection risks. |

---

## 3. Anticoagulant Monitoring & Warfarin Reversal (ID: N-O01 to N-O04)

### Clinical Sourcing & Evidence Base
* **Warfarin Reversal Guidelines:** **9th Edition of the ACCP Evidence-Based Clinical Practice Guidelines (2012)**.
  * *Organization:* American College of Chest Physicians (CHEST).
  * *Reference:* Holbrook, A., et al. (2012). "Evidence-based management of anticoagulant therapy: Antithrombotic Therapy and Prevention of Thrombosis, 9th ed: American College of Chest Physicians Evidence-Based Clinical Practice Guidelines." *Chest*, 141(2 Suppl), e152S-e184S.
* **National Patient Safety Goals (NPSG.03.05.01):** **The Joint Commission guidelines on anticoagulant safety**.
  * *Organization:* The Joint Commission (TJC).

### Clinical Data Mapping
| Knowledge Node ID | Protocol Description | Sourced Standard / Clinical Justification |
|-------------------|----------------------|-------------------------------------------|
| **N-O01** | Outpatient critical INR (> 5.0) 2-hour notification | Joint Commission National Patient Safety Goals on laboratory critical result notification timelines. |
| **N-O02** | Hold Warfarin, no routine Vitamin K for INR 5.0 to 9.0 | CHEST 2012 recommendation (Grade 2B) for patients taking VKAs with INRs between 5.0 and 9.0 and no bleeding, favoring holding doses over administering Vitamin K. |
| **N-O03** | Oral Vitamin K (2.5-5 mg) for INR > 9.0 without bleeding | CHEST 2012 recommendation (Grade 2C) to administer low-dose oral Vitamin K to avoid rapid coagulopathy correction while lowering risk of bleeding. |
| **N-O04** | Anti-Pattern: Routine Vitamin K for INR < 5.0 | CHEST consensus stating that correction below INR 5.0 is unnecessary and induces warfarin resistance, raising thrombosis risks. |
