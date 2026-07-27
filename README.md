# IHTC Dynamics

This project implements scheduling policies for operating rooms and surgeons while respecting hard constraints on capacity. It includes **MyopicPolicy** and **LookAheadPolicy** for scheduling decisions, along with a **SolutionComparator** to compare results against a reference solution.

## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [Usage](#usage)
- [Dataset](#dataset)
- [Policies](#policies)
- [Solution Comparison](#solution-comparison)

---

## Overview

The goal of this project is to schedule surgeries by assigning surgeons and operating theaters while minimizing constraint violations. The implemented policies adhere to the following constraints:

- **H3:** Maximum daily surgery time for each surgeon.
- **H4:** Maximum daily capacity of each operating theater.
- **S5, S6:** Additional cost constraints for open operating theaters and surgeon transfers.

The **LookAheadPolicy** considers future days in its planning horizon, while the **MyopicPolicy** makes greedy decisions for the current day only.

---

## Project Structure

The project consists of the following directories and files:

```
PRJ_IHTCDYN/
│── data/                    # Folder for test datasets
│   ├── ihtc2024_test_dataset/
│   ├── ihtc2024_test_solutions/
│── results/
│   ├── SolutionComparator.py  # Compares policies with reference solutions
│── solvers/
│   ├── policy_myopic.py       # Myopic policy implementation
│   ├── policy_lookahead.py    # LookAhead policy implementation
│── example.ipynb              # Jupyter Notebook for running experiments
│── README.md                  # read me
└── Report_IHTC.pdf            # Project Report
```

---

## Usage

The **example.ipynb** notebook contains step-by-step execution of both **MyopicPolicy** and **LookAheadPolicy**. Open the notebook and follow the instructions inside to:

1. Load the dataset.
2. Initialize and execute the policies.
3. Compare the results using **SolutionComparator**.

---

## Dataset

The datasets for this project can be downloaded from:

🔗 [IHTC 2024 Dataset](https://ihtc2024.github.io/)

Each dataset contains:

- `days`: Total number of days in the dataset.
- `patients`: List of patients with fields `"id"`, `"surgeon_id"`, `"surgery_duration"`.
- `surgeons`: Objects with `"id"` and `"max_surgery_time"` (availability per day).
- `operating_theaters`: Objects with `"id"` and `"availability"` (daily capacity).
- `weights`: Contains `"open_operating_theater"` and `"surgeon_transfer"` (used for cost calculations).

---

## Policies

### **1. Myopic Policy**
- A greedy approach that assigns surgeries without considering future days.
- Only constraints **H3** (maximum surgeon time) and **H4** (maximum OT capacity) are respected.

### **2. LookAhead Policy**
- Uses a look-ahead strategy to optimize assignments considering future days.
- Supports a configurable **horizon** for planning.
- Implements a **bonus system** to prioritize scheduling patients.

---

## Solution Comparison

The **SolutionComparator** compares the performance of scheduling policies against a reference solution.

To see how policies are evaluated and compared, open **example.ipynb**, which provides a complete execution of **MyopicPolicy** and **LookAheadPolicy**, including a performance comparison with the reference solution.

The output provides:
- The number of mandatory and optional patients scheduled.
- Differences between the policy and the reference solution.


## Authors

- Damiano Giallongo
- Giancarlo D’Urso
- Letizia Greco
- Elia Zonta
