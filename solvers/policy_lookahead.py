import math
import copy
import random

class LookAheadPolicy:
    def __init__(self, horizon, bonus_per_patient):
        """
        :param horizon: number of days to look ahead
        :param bonus_per_patient: positive value to reward scheduling each patient
        """
        self.horizon = horizon
        self.bonus_per_patient = bonus_per_patient
        self.state = None
        self.total_cost = 0.0  # Accumulates daily costs

    def run(self, dataset):
        """
        Executes the LookAheadPolicy for all days in the dataset,
        computing and returning:
            - final state (state)
            - total_cost (sum of day-by-day costs)
        """
        # Reset total cost
        self.total_cost = 0.0
        state = self.initialize_state(dataset)
        num_days = dataset["days"]

        for day in range(num_days):
            state["current_day"] = day

            # Update surgeons' capacity (H3)
            for sg in dataset["surgeons"]:
                s_id = sg["id"]
                if day < len(sg["max_surgery_time"]):
                    state["remaining_capacity_surgeons"][s_id] = sg["max_surgery_time"][day]
                else:
                    state["remaining_capacity_surgeons"][s_id] = 0

            # Update operating theaters' capacity (H4)
            for ot in dataset["operating_theaters"]:
                t_id = ot["id"]
                if day < len(ot["availability"]):
                    state["remaining_capacity_theaters"][t_id] = ot["availability"][day]
                else:
                    state["remaining_capacity_theaters"][t_id] = 0

            # Decide today's assignments and apply them
            assignments_today = self.decide(state)
            self._apply_action(state, assignments_today)

            # Compute today's cost and accumulate it
            day_cost = self._compute_cost_one_day(state, assignments_today)
            self.total_cost += day_cost

            print(f"=== DAY {day} ===")
            print("Assignments:")
            for a in assignments_today:
                print(a)
            print(f"Day cost = {day_cost}, Tot cost so far = {self.total_cost}\n")

        # Return both the final state and the total cost
        return state, self.total_cost

    def initialize_state(self, dataset):
        """
        Initializes the state by setting day=0 and defining fields
        for surgeons' and theaters' capacity, plus the structure 
        to store assignments.
        """
        self.state = {
            "current_day": 0,
            "dataset": dataset,
            "patients_state": {},
            "remaining_capacity_surgeons": {},
            "remaining_capacity_theaters": {},
            "assignments_by_day": {}
        }

        # Mark all patients as "unscheduled"
        for p in dataset["patients"]:
            p_id = p["id"]
            self.state["patients_state"][p_id] = {"scheduled": False}

        return self.state

    def decide(self, state):
        """
        Chooses the best plan for the current day among multiple candidate plans.
        Evaluates immediate cost plus expected future cost (through lookahead).
        Returns the plan (list of assignments) for the current day.
        """
        day = state["current_day"]
        dataset = state["dataset"]

        best_action = []
        best_cost = math.inf

        # Build candidate daily plans
        candidate_actions = self._build_candidate_plans(state)

        # Evaluate each candidate plan, summing immediate and future cost
        for action_today in candidate_actions:
            tmp_state = copy.deepcopy(state)
            self._apply_action(tmp_state, action_today)
            cost_now = self._compute_cost_one_day(tmp_state, action_today)

            if (self.horizon > 1) and (day < dataset["days"] - 1):
                future_cost = self._rollout_lookahead(tmp_state, day + 1, self.horizon - 1)
            else:
                future_cost = 0.0

            total_cost = cost_now + future_cost
            if total_cost < best_cost:
                best_cost = total_cost
                best_action = action_today

        return best_action

    def _rollout_lookahead(self, state, day, horizon_left):
        """
        Looks ahead recursively for future days, evaluating multiple
        candidate plans each day to find the minimal total cost.
        """
        dataset = state["dataset"]
        if (day >= dataset["days"]) or (horizon_left <= 0):
            return 0.0

        best_local_cost = math.inf
        state["current_day"] = day

        candidate_actions = self._build_candidate_plans(state)
        if not candidate_actions:
            return 0.0

        # Simulate each candidate action to find the best one
        for action_day in candidate_actions:
            sim_state = copy.deepcopy(state)
            self._apply_action(sim_state, action_day)
            cost_now = self._compute_cost_one_day(sim_state, action_day)
            cost_future = self._rollout_lookahead(sim_state, day + 1, horizon_left - 1)
            total = cost_now + cost_future
            if total < best_local_cost:
                best_local_cost = total

        return best_local_cost

    def _build_candidate_plans(self, state):
        """
        Returns a list of possible assignment plans for the current day.
        Each plan is generated with a different strategy.
        All strategies prioritize mandatory patients before optional ones.
        """
        plans = []

        # Strategy 1: simple greedy (no special sorting for optional patients)
        tmp_state_1 = copy.deepcopy(state)
        plan_1 = self._build_greedy_plan(tmp_state_1, sort_key=None)
        plans.append(plan_1)

        # Strategy 2: greedy, sorting optional patients by ascending surgery duration
        tmp_state_2 = copy.deepcopy(state)
        plan_2 = self._build_greedy_plan(tmp_state_2, sort_key=lambda p: p["surgery_duration"])
        plans.append(plan_2)

        # Strategy 3: greedy, sorting optional patients by descending surgery duration
        tmp_state_3 = copy.deepcopy(state)
        plan_3 = self._build_greedy_plan(tmp_state_3, sort_key=lambda p: -p["surgery_duration"])
        plans.append(plan_3)

        # Strategy 4: greedy, optional patients in random order
        tmp_state_4 = copy.deepcopy(state)
        plan_4 = self._build_greedy_plan_random(tmp_state_4)
        plans.append(plan_4)

        return plans

    def _build_greedy_plan(self, state, sort_key=None):
        """
        Builds a greedy plan by assigning mandatory patients first (in their
        original order), then optional patients ordered by sort_key if provided.
        """
        assignments = []
        patients_list = self._get_patients_of_day(state, sort_key=sort_key)

        for pat in patients_list:
            ass = self._find_feasible_assignment_greedy(state, pat)
            if ass is not None:
                self._apply_assignment_in_memory(state, pat, ass)
                assignments.append(ass)

        return assignments

    def _build_greedy_plan_random(self, state):
        """
        Builds a greedy plan by assigning mandatory patients first (original order),
        then optional patients in a random order.
        """
        assignments = []
        mandatory_patients, optional_patients = self._split_mandatory_and_optional(state)
        random.shuffle(optional_patients)
        patients_list = mandatory_patients + optional_patients

        for pat in patients_list:
            ass = self._find_feasible_assignment_greedy(state, pat)
            if ass is not None:
                self._apply_assignment_in_memory(state, pat, ass)
                assignments.append(ass)

        return assignments

    def _split_mandatory_and_optional(self, state):
        """
        Splits unscheduled patients into two lists: mandatory and optional.
        """
        mandatory_patients = []
        optional_patients = []
        for pat in state["dataset"]["patients"]:
            pid = pat["id"]
            is_scheduled = state["patients_state"].get(pid, {}).get("scheduled", False)
            if not is_scheduled:
                if pat["mandatory"]:
                    mandatory_patients.append(pat)
                else:
                    optional_patients.append(pat)
        return mandatory_patients, optional_patients

    def _get_patients_of_day(self, state, sort_key=None):
        """
        Returns the list of unscheduled patients for the current day,
        prioritizing mandatory patients first. If sort_key is provided,
        it is applied only to optional patients.
        """
        mandatory_patients, optional_patients = self._split_mandatory_and_optional(state)
        if sort_key is not None:
            optional_patients.sort(key=sort_key)
        return mandatory_patients + optional_patients

    def _find_feasible_assignment_greedy(self, state, patient):
        """
        Checks whether the patient's required surgeon and at least one operating theater
        have enough capacity. If so, returns a feasible assignment; otherwise None.
        """
        needed_time = patient["surgery_duration"]
        surg_id = patient["surgeon_id"]

        if state["remaining_capacity_surgeons"].get(surg_id, 0) < needed_time:
            return None

        feasible_ots = []
        for ot_id, cap in state["remaining_capacity_theaters"].items():
            if cap >= needed_time:
                feasible_ots.append(ot_id)

        if not feasible_ots:
            return None

        chosen_ot = feasible_ots[0]
        return {
            "patient_id": patient["id"],
            "surgeon_id": surg_id,
            "ot_id": chosen_ot
        }

    def _apply_assignment_in_memory(self, state, patient, assignment):
        """
        Updates the state by reducing the capacity of the assigned surgeon and theater,
        and marks the patient as scheduled on the current day.
        """
        needed = patient["surgery_duration"]
        s_id = assignment["surgeon_id"]
        ot_id = assignment["ot_id"]

        state["remaining_capacity_surgeons"][s_id] -= needed
        state["remaining_capacity_theaters"][ot_id] -= needed

        day = state["current_day"]
        day_assigns = state.setdefault("assignments_by_day", {}).setdefault(day, [])
        day_assigns.append(assignment)

        pid = patient["id"]
        state["patients_state"].setdefault(pid, {})
        state["patients_state"][pid]["scheduled"] = True
        state["patients_state"][pid]["scheduled_day"] = day

    def _apply_action(self, state, action_today):
        """
        Applies a list of assignments for the current day to the state.
        """
        for a in action_today:
            pat = self._get_patient_by_id(state["dataset"], a["patient_id"])
            self._apply_assignment_in_memory(state, pat, a)

    def _compute_cost_one_day(self, state, action_today):
        """
        Computes the cost for the current day according to S5, S6,
        plus a bonus for each scheduled patient if specified.
        """
        dataset = state["dataset"]
        day = state["current_day"]
        day_assigns = state.get("assignments_by_day", {}).get(day, [])
        if not day_assigns:
            return 0.0

        # Cost S5: opening operating theaters
        used_ots = set(a["ot_id"] for a in day_assigns)
        cost_s5 = len(used_ots) * dataset["weights"]["open_operating_theater"]

        # Cost S6: surgeon transfers
        chir2ots = {}
        for a in day_assigns:
            sid = a["surgeon_id"]
            ot = a["ot_id"]
            chir2ots.setdefault(sid, set()).add(ot)

        cost_s6 = sum((len(ots) - 1) * dataset["weights"]["surgeon_transfer"] 
                      for ots in chir2ots.values() if len(ots) > 1)

        # Bonus for each assigned patient
        bonus = self.bonus_per_patient * len(action_today)

        return cost_s5 + cost_s6 - bonus

    def _get_patient_by_id(self, dataset, pid):
        """
        Returns the patient object from the dataset given a patient ID,
        or None if not found.
        """
        for p in dataset["patients"]:
            if p["id"] == pid:
                return p
        return None

