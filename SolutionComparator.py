import json

class SolutionComparator:
    """
    This class allows:
      1) Loading the "reference solution" from a JSON file,
      2) Running a given policy on a dataset and comparing the results with the reference solution.
    """

    def __init__(self, solution_file):
        """
        :param solution_file: path to the JSON solution file (e.g., "sol_test01.json")
        """
        self.solution_file = solution_file
        self.solution_data = self._load_solution_json(solution_file)

    def _load_solution_json(self, filename):
        with open(filename, "r") as f:
            return json.load(f)

    def run_policy(self, policy, dataset, init_state_fn):
        """
        Runs the policy from day 0 to the final day and returns the final state.
        
        :param policy: the policy to execute (MyopicPolicy or LookAheadPolicy)
        :param dataset: the dataset containing patient, surgeon, and operating room data
        :param init_state_fn: function to initialize the state
        
        :return: the final state after executing the policy
        """
        state = init_state_fn(dataset)  # Initialize the state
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

            # Update operating rooms' capacity (H4)
            for ot in dataset["operating_theaters"]:
                t_id = ot["id"]
                if day < len(ot["availability"]):
                    state["remaining_capacity_theaters"][t_id] = ot["availability"][day]
                else:
                    state["remaining_capacity_theaters"][t_id] = 0

            # Decide the assignments for the day
            action_today = policy.decide(state)

            # Apply the chosen assignments
            policy._apply_action(state, action_today)

        return state

    def compare_policy(self, policy, dataset, init_state_fn):
        """
        Compares the results of a policy with the reference solution.

        :param policy: the policy to test (MyopicPolicy or LookAheadPolicy)
        :param dataset: the test dataset
        :param init_state_fn: function to initialize the state

        :return: a report with the comparison results
        """
        # 1) Execute the policy
        state_final = self.run_policy(policy, dataset, init_state_fn)

        # 2) Analyze the reference solution
        sol_stats = self._compute_solution_stats(dataset)

        # 3) Analyze the policy results
        policy_stats = self._compute_policy_stats(dataset, state_final)

        # 4) Create a comparison report
        report = {
            "solution_file": self.solution_file,
            "policy_name": policy.__class__.__name__,
            "solution_stats": sol_stats,
            "policy_stats": policy_stats
        }

        self._print_report(report)
        return report

    def _compute_solution_stats(self, dataset):
        """
        Counts how many patients (mandatory/optional) are scheduled in the reference solution.
        """
        mand_total = 0
        mand_assigned = 0
        opt_total = 0
        opt_assigned = 0

        pid2mandatory = {p["id"]: p["mandatory"] for p in dataset["patients"]}

        for psol in self.solution_data.get("patients", []):
            pid = psol["id"]
            admission_day = psol.get("admission_day", "none")

            if pid2mandatory.get(pid, False):
                mand_total += 1
                if admission_day != "none":
                    mand_assigned += 1
            else:
                opt_total += 1
                if admission_day != "none":
                    opt_assigned += 1

        return {
            "mandatory_total": mand_total,
            "mandatory_assigned": mand_assigned,
            "optional_total": opt_total,
            "optional_assigned": opt_assigned
        }

    def _compute_policy_stats(self, dataset, state):
        """
        Counts how many mandatory/optional patients the policy scheduled.
        """
        mand_total = 0
        mand_assigned = 0
        opt_total = 0
        opt_assigned = 0

        for p in dataset["patients"]:
            pid = p["id"]
            if p["mandatory"]:
                mand_total += 1
            else:
                opt_total += 1

            sched_info = state["patients_state"].get(pid, {})
            if sched_info.get("scheduled", False):
                if p["mandatory"]:
                    mand_assigned += 1
                else:
                    opt_assigned += 1

        return {
            "mandatory_total": mand_total,
            "mandatory_assigned": mand_assigned,
            "optional_total": opt_total,
            "optional_assigned": opt_assigned
        }

    def _print_report(self, report):
        """
        Prints a report comparing the policy and the reference solution.
        """
        print("=== Comparison with the reference solution:", report["solution_file"], "===")
        print("Policy:", report["policy_name"])

        sol_s = report["solution_stats"]
        pol_s = report["policy_stats"]

        print("--- Reference Solution ---")
        print(f"Mandatory: {sol_s['mandatory_assigned']}/{sol_s['mandatory_total']}, ",
              f"Optional: {sol_s['optional_assigned']}/{sol_s['optional_total']}")

        print("--- Policy Result ---")
        print(f"Mandatory: {pol_s['mandatory_assigned']}/{pol_s['mandatory_total']}, ",
              f"Optional: {pol_s['optional_assigned']}/{pol_s['optional_total']}")
        print("====================================")
