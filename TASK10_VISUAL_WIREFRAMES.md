# Frontend Visual Wireframes (Phase 6)

This document provides layout schemas and visual hierarchy for the core views of the Health Intelligence Platform.

---

## 1. Homepage Wireframe (Dual Hero)

```text
+---------------------------------------------------------------------------------------------------+
|  [Logo] MPHO: Health Intelligence Hub               [Dashboard]  [Districts]  [Architecture]      |
+---------------------------------------------------------------------------------------------------+
|  STATE OVERVIEW                                     |  PLATFORM STATISTICS [Recruiter Showcase]   |
|  Avg Composite: 54.2 | 36 Districts | 640 Metrics   |  [ETL: Active] [Scoring Engine: Optimal]    |
+---------------------------------------------------------------------------------------------------+
|                                                     |                                             |
|  SYSTEM EFFICIENCY (Quadrant)                       |  GEOSPATIAL DISTRIBUTION (Map)              |
|  Y: Service Delivery Index                          |                                             |
|  X: Infrastructure Index                            |             +-----------+                   |
|                                                     |            /            |                   |
|   High SDI            |   High SDI                  |           |   [Map of   |                   |
|   Low Infra           |   High Infra                |            \  Maha.]   /                    |
|       *               |        *    *               |             |         |                     |
|  ---------------------+-------------------          |             +---------+                     |
|            *          |                             |                                             |
|   Low SDI             |   Low SDI                   |   [Legend: <30] [30-70] [>70]               |
|   Low Infra           |   High Infra                |                                             |
|                       |                             |                                             |
+---------------------------------------------------------------------------------------------------+
|  ACTIONABLE INTELLIGENCE (Policy Insights)                                                        |
|                                                                                                   |
|  [!] Replication Candidate         [!] Critical Outlier              [i] System Warning           |
|  Palghar: High SDI despite         Mumbai: 142% ANC Registration     Gadchiroli: Severe doctor    |
|  low infrastructure.               (Statistical Anomaly)             shortage flagged.            |
+---------------------------------------------------------------------------------------------------+
```

---

## 2. District Detail Wireframe

```text
+---------------------------------------------------------------------------------------------------+
|  < Back to State                      SINDHUDURG DISTRICT PROFILE                                 |
+---------------------------------------------------------------------------------------------------+
|  PERFORMANCE OVERVIEW                                                                             |
|  Composite Score: 92.4 (Rank #1) [High Confidence: 94%]                                           |
|  Service Delivery: 95.1 (#1)   |   Infrastructure: 88.2 (#3)                                      |
+---------------------------------------------------------------------------------------------------+
|  RANK EXPLAINABILITY (Why Did They Score 92.4?)                                                   |
|                                                                                                   |
|  [+] Positive Drivers                        [-] Negative Drivers                                 |
|  * Sub-center Density is 40% > Median        * Low Specialist Doctor Availability                 |
|  * Full Immunization at 98%                  * Moderate infrastructure gaps in Block X            |
+---------------------------------------------------------------------------------------------------+
|  DIAGNOSTIC RADAR (vs State Median)          |  COMPONENT BREAKDOWN (Metric Drilldown)            |
|                                              |                                                    |
|           Maternal Health                    |  Metric              | Value | State Median | Rank |
|                 *                            |  --------------------+-------+--------------+------|
|     Infra   *       *    Child Health        |  ANC Registration    | 95%   | 82%          | #2   |
|           *           *                      |  Sub-centers/Lakh    | 4.2   | 2.1          | #1   |
|          Human Resources                     |  ...                 | ...   | ...          | ...  |
+----------------------------------------------+----------------------------------------------------+
```

---

## 3. Quadrant View Details (Interactive Layer)
* **Hover State**: Hovering over a plot point (e.g., Sindhudurg) reveals a glassmorphic tooltip containing: `District Name, SDI Score, Infra Score, and Quadrant Classification (e.g., "Model District")`.
* **Sync State**: Hovering over a dot highlights the corresponding polygon on the Choropleth map in the adjacent pane.

---

## 4. Map Interaction Flow & GeoJSON UX
* **Base Map**: Rendered using a diverging color palette (Teal to Coral).
* **Hovering standard district (e.g., Pune)**: Standard tooltip `Pune | Score: 88.1`.
* **Hovering merged polygon (e.g., Mumbai City + Suburban)**: Tooltip reads `Mumbai Region (Contains 2 Districts). Click to view breakdown.`
* **Click Action on Merged Polygon**: Opens a "Disambiguation Modal":
  ```text
  [Modal]
  MUMBAI REGION SELECTED
  This geographical boundary contains two distinct administrative districts. 
  Please select which profile to view:
  [ Mumbai City (Rank #5) ]   [ Mumbai Suburban (Rank #12) ]
  ```

---

## 5. Mobile Layout Strategy
* **Grid Collapse**: The dual-hero on desktop becomes a stacked view on mobile: `KPIs -> Policy Insights -> Map -> Quadrant -> Leaderboard`.
* **Map Behaviour**: The map becomes static or requires a two-finger pan to avoid trapping the user's scroll.
* **Tables**: The Component Breakdown table transforms into expandable cards for each metric to avoid horizontal scrollbars.

---

## 6-8. System States (Loading, Empty, Error)
* **Loading State**: Skeleton loaders for the map and quadrant, displaying clean, standard loading indicators such as "Loading dashboard...", "Loading district profile...", or "Loading geospatial layer...". Never simulate artificial background processing.
* **Empty State**: If API returns 0 districts (e.g., bad year filter): `No data available for the selected parameters. Try adjusting the year.`
* **Error State**: `[API Connection Failed]. Our backend analytical engine is currently unreachable. Please ensure the Python FastAPI server is running on port 8000.`

---

## 9. Synthetic Dataset Disclosure UX
* **Header Banner (Dismissible)**: A small, muted gray banner at the bottom of the page: *"Note: Certain demographic and health metrics are synthetic replacements for demonstration purposes. See Methodology for details."*
* **Metric Badges**: In the Component Breakdown table, any synthetic metric has a subtle `[S]` badge next to it. Hovering explains: `Synthetic Data fallback used due to source unavailability.`

---

## 10. Architecture Page Layout (Recruiter Showcase)
```text
+---------------------------------------------------------------------------------------------------+
|  [Logo] MPHO                                                                      [Back to Dash]  |
+---------------------------------------------------------------------------------------------------+
|  PLATFORM ARCHITECTURE & ENGINEERING LIFECYCLE                                                    |
|                                                                                                   |
|  [1. Data Sources] ---> [2. ETL Pipelines] ---> [3. Data Warehouse] ---> [4. Scoring Engine]      |
|  (HMIS, LGD, RHS)       (Validation, Clean)     (PostgreSQL EAV)         (Winsorization, Outliers)|
|                                                                                    |              |
|  [6. Frontend] <------- [5. REST API] <--------------------------------------------+              |
|  (React/Vite)           (FastAPI, PostGIS)                                                        |
+---------------------------------------------------------------------------------------------------+
|  STATISTICAL OUTLIER ENGINE                      |  WINSORIZED SCALING                            |
|  Explanation of how 142% ANC is flagged rather   |  Explanation of how Mumbai's population size   |
|  than breaking the statistical curve.            |  is scaled to prevent scoring distortions.     |
+---------------------------------------------------------------------------------------------------+
```

---

## 11. Recruiter Journey
1. Recruiter lands on Home.
2. Immediately sees "Platform Statistics" (4 ETL Pipelines, FastAPI, 45 Tests).
3. Notices the Architecture link in the top nav and clicks it.
4. Reviews the system diagram, realizing this is a full-stack data engineering project, not just a React template.
5. Returns to dashboard, hovers over the Quadrant, clicks the map, and views a district profile to verify frontend polish.

---

## 12. Policymaker Journey
1. Policymaker lands on Home.
2. Ignores the tech stats. Looks directly at the "Actionable Intelligence" cards.
3. Sees a "Critical Intervention Zone" alert for Gadchiroli.
4. Clicks the alert, navigating to Gadchiroli's profile.
5. Reads the "Rank Explainability" section to understand *why* Gadchiroli is failing.
6. Downloads or notes the negative drivers (e.g., severe doctor shortage) for their budget meeting.

---

### End of Wireframes
Pending your review and approval. No React implementation has commenced.
