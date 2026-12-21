import unittest
import pandas as pd

from tools.data_tools import (
    get_dataset_overview,
    get_descriptive_statistics,
    detect_missing_and_duplicates,
    filter_dataset,
    aggregate_dataset,
    sort_dataset,
    analyze_correlation,
    assess_data_quality
)


class TestDataTools(unittest.TestCase):

    def setUp(self):

        self.df = pd.DataFrame({
            "Employee": [
                "Pavan", "Kiran", "Rahul", "Arjun", "Ravi"
            ],
            "Department": [
                "IT", "HR", "IT", "Finance", "IT"
            ],
            "Salary": [
                60000, 50000, 70000, 55000, 80000
            ],
            "Experience": [4, 3, 5, 2, 6]
        })

    def test_dataset_overview(self):

        result = get_dataset_overview(self.df)

        self.assertEqual(result["total_rows"], 5)
        self.assertEqual(result["total_columns"], 4)

    def test_descriptive_statistics(self):

        result = get_descriptive_statistics(
            self.df, "Salary"
        )

        self.assertEqual(
            result["Salary"]["mean"], 63000
        )

    def test_missing_and_duplicates(self):

        result = detect_missing_and_duplicates(self.df)

        self.assertEqual(result["duplicate_rows"], 0)
        self.assertEqual(result["total_missing_values"], 0)

    def test_filter_dataset(self):

        result = filter_dataset(
            self.df,
            [{
                "column": "Salary",
                "operator": "gt",
                "value": 60000
            }]
        )

        self.assertEqual(result["filtered_rows"], 2)

    def test_aggregate_dataset(self):

        result = aggregate_dataset(
            self.df,
            group_by=[],
            aggregations={"Salary": "sum"}
        )

        self.assertEqual(
            result["data"][0]["Salary_sum"], 315000
        )

    def test_sort_dataset(self):

        result = sort_dataset(
            self.df,
            sort_by=["Salary"],
            ascending=False,
            limit=1
        )

        self.assertEqual(
            result["data"][0]["Employee"], "Ravi"
        )

    def test_correlation(self):

        result = analyze_correlation(
            self.df,
            columns=["Salary", "Experience"]
        )

        self.assertEqual(len(result["correlations"]), 1)

        self.assertGreater(
            result["correlations"][0]["correlation"], 0
        )

    def test_data_quality(self):

        result = assess_data_quality(self.df)

        self.assertEqual(result["quality_score"], 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)