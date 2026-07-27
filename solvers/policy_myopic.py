###############################################################################
# "Myopic" (greedy) policy that respects **only** constraints H3 and H4:
#
#  - H3 (Surgeon max daily surgery time):
#       The sum of the durations of surgeries assigned to a surgeon in a day
#       cannot exceed their maximum available time.
#  - H4 (OT max daily capacity):
#       The sum of the durations of surgeries in an operating theater in a day
#       cannot exceed the daily capacity of the OT.
#
# All other constraints (H1, H2, H5, H6, H7, etc.) are IGNORED in this version.
###############################################################################


class MyopicPolicy:
    """
    "Myopic" policy that strictly adheres to the HARD constraints H3 and H4.
    All other constraints (H1, H2, H5, H6, H7, etc.) are not considered.
    """

    def __init__(self):
        pass

    # State initialization function
    def initialize_state(self, dataset):
        """
        Initializes the state by setting day=0, defining the fields
        for the capacity of surgeons and theaters, and marking all patients as 'unscheduled'.
        """
        state = {
            "current_day": 0,
            "dataset": dataset,
            "patients_state": {},
            "remaining_capacity_surgeons": {},
            "remaining_capacity_theaters": {}
        }

        # Initialize patients_state (all unscheduled by default)
        for p in dataset["patients"]:
            p_id = p["id"]
            state["patients_state"][p_id] = {"scheduled": False}

        return state

    def run(self, dataset):
        """
        Executes the policy for all days in the dataset.
        Returns the final state (state) at the end.
        """
        # 1) Initialize the state
        state = self.initialize_state(dataset)
        num_days = dataset["days"]

        # 2) Loop over the days
        for day in range(num_days):
            state["current_day"] = day

            # Update each surgeon's capacity (H3)
            for sg in dataset["surgeons"]:
                s_id = sg["id"]
                if day < len(sg["max_surgery_time"]):
                    state["remaining_capacity_surgeons"][s_id] = sg["max_surgery_time"][day]
                else:
                    state["remaining_capacity_surgeons"][s_id] = 0

            # Update each operating theater's capacity (H4)
            for ot in dataset["operating_theaters"]:
                t_id = ot["id"]
                if day < len(ot["availability"]):
                    state["remaining_capacity_theaters"][t_id] = ot["availability"][day]
                else:
                    state["remaining_capacity_theaters"][t_id] = 0

            # 3) For day `day`, build the assignments
            action_today = self.decide(state)


            print(f"=== DAY {day} ===")
            print("Executed assignments:")
            for a in action_today:
                print(a)

            # 4) Apply the decisions to the state
            self._apply_action(state, action_today)

        # 5) Return the final state
        return state

    def decide(self, state):
        """
        Plans patients for the current day, considering only H3 and H4.
        """
        dataset = state["dataset"]

        # 1) Select patients who are NOT yet scheduled (ignoring H5, H6, etc.)
        unscheduled_patients = []
        for pat in dataset["patients"]:
            pid = pat["id"]
            # Skip if already scheduled
            if state["patients_state"].get(pid, {}).get("scheduled", False):
                continue
            # No check on release_day or due_date
            unscheduled_patients.append(pat)

        # 2) Simple sorting (ascending by surgery_duration)
        unscheduled_patients.sort(key=lambda p: p["surgery_duration"])

        assignments = []
        # 3) For each patient, find a (theater, surgeon) match that respects H3 and H4
        for patient in unscheduled_patients:
            assignment = self._find_feasible_assignment(state, patient)
            if assignment is not None:
                self._commit_assignment(state, patient, assignment)
                assignments.append(assignment)

        return assignments

    def _find_feasible_assignment(self, state, patient):
        """
        Finds a feasible (theater, surgeon) combination based only on
        the HARD constraints H3 (surgeon capacity) and H4 (operating theater capacity).
        """
        needed_time = patient["surgery_duration"]
        s_id = patient["surgeon_id"]

        # H3: Check surgeon capacity
        surg_remaining = state["remaining_capacity_surgeons"].get(s_id, 0)
        if surg_remaining < needed_time:
            return None

        # H4: Find at least one OT with enough remaining capacity
        feasible_theaters = [
            t_id for t_id, rem_cap in state["remaining_capacity_theaters"].items()
            if rem_cap >= needed_time
        ]

        if not feasible_theaters:
            return None

        # Greedy choice: select the first available OT
        chosen_theater = feasible_theaters[0]
        return {
            "patient_id": patient["id"],
            "theater_id": chosen_theater,
            "surgeon_id": s_id
        }

    def _commit_assignment(self, state, patient, assignment):
        """
        Updates the state of the operating theater and surgeon, and marks the patient as scheduled.
        """
        needed_time = patient["surgery_duration"]

        # Decrease surgeon capacity (H3)
        s_id = assignment["surgeon_id"]
        state["remaining_capacity_surgeons"][s_id] -= needed_time

        # Decrease operating theater capacity (H4)
        t_id = assignment["theater_id"]
        state["remaining_capacity_theaters"][t_id] -= needed_time

        # Mark the patient as scheduled
        p_id = assignment["patient_id"]
        state["patients_state"].setdefault(p_id, {})["scheduled"] = True
        state["patients_state"][p_id]["scheduled_day"] = state["current_day"]

    def _apply_action(self, state, action_today):
        """
        Applies a list of assignments to the state using _commit_assignment.
        """
        dataset = state["dataset"]
        for assignment in action_today:
            p_id = assignment["patient_id"]
            # Find patient data
            patient = next((p for p in dataset["patients"] if p["id"] == p_id), None)
            if patient:
                self._commit_assignment(state, patient, assignment)