import unittest
import pandas as pd
import base64

from tools.visualization_tools import (
    generate_bar_chart,
    generate_line_chart,
    generate_pie_chart,
    generate_scatter_plot,
    generate_histogram,
    generate_box_plot,
    generate_correlation_heatmap,
    recommend_charts
)


class TestVisualizationTools(unittest.TestCase):

    def setUp(self):

        self.df = pd.DataFrame({
            "Employee": [
                "Pavan", "Kiran", "Rahul",
                "Arjun", "Ravi"
            ],
            "Department": [
                "IT", "HR", "Finance", "IT", "HR"
            ],
            "Salary": [
                60000, 50000, 55000, 80000, 65000
            ],
            "Experience": [4, 3, 2, 6, 5],
            "Date": pd.date_range(
                "2026-01-01",
                periods=5,
                freq="D"
            )
        })

    # Reusable PNG validation

    def assert_valid_image(self, result):

        self.assertIn("image", result)

        image_bytes = base64.b64decode(
            result["image"],
            validate=True
        )

        self.assertTrue(
            image_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        )

    # TC01 - Vertical Bar Chart

    def test_01_vertical_bar_chart(self):

        result = generate_bar_chart(
            self.df,
            x_column="Employee",
            y_column="Salary"
        )

        self.assertEqual(result["chart_type"], "bar")
        self.assertEqual(result["orientation"], "vertical")
        self.assertEqual(result["total_records"], 5)

        self.assert_valid_image(result)

    # TC02 - Horizontal Bar Chart

    def test_02_horizontal_bar_chart(self):

        result = generate_bar_chart(
            self.df,
            x_column="Employee",
            y_column="Experience",
            orientation="horizontal"
        )

        self.assertEqual(
            result["orientation"], "horizontal"
        )

        self.assert_valid_image(result)

    # TC03 - Line Chart

    def test_03_line_chart(self):

        result = generate_line_chart(
            self.df,
            x_column="Date",
            y_column="Salary",
            sort_x=True
        )

        self.assertEqual(result["chart_type"], "line")
        self.assertEqual(result["total_records"], 5)

        self.assert_valid_image(result)

    # TC04 - Moving Average

    def test_04_moving_average(self):

        result = generate_line_chart(
            self.df,
            x_column="Date",
            y_column="Salary",
            moving_average=3
        )

        self.assertEqual(result["moving_average"], 3)

        self.assert_valid_image(result)

    # TC05 - Pie Chart

    def test_05_pie_chart(self):

        result = generate_pie_chart(
            self.df,
            category_column="Department",
            value_column="Salary"
        )

        self.assertEqual(result["chart_type"], "pie")
        self.assertEqual(result["total_categories"], 3)
        self.assertEqual(result["total_value"], 310000)

        self.assertAlmostEqual(
            sum(result["percentages"].values()),
            100,
            delta=0.02
        )

        self.assert_valid_image(result)

    # TC06 - Donut Chart

    def test_06_donut_chart(self):

        result = generate_pie_chart(
            self.df,
            category_column="Department",
            value_column="Salary",
            chart_type="donut"
        )

        self.assertEqual(result["chart_type"], "donut")

        self.assert_valid_image(result)

    # TC07 - Scatter Plot

    def test_07_scatter_plot(self):

        result = generate_scatter_plot(
            self.df,
            x_column="Experience",
            y_column="Salary"
        )

        self.assertEqual(result["chart_type"], "scatter")
        self.assertEqual(result["total_records"], 5)
        self.assertGreater(result["correlation"], 0)

        self.assert_valid_image(result)

    # TC08 - Scatter Plot with Trend Line

    def test_08_scatter_trend_line(self):

        result = generate_scatter_plot(
            self.df,
            x_column="Experience",
            y_column="Salary",
            trend_line=True
        )

        self.assertTrue(result["trend_line"])

        self.assert_valid_image(result)

    # TC09 - Histogram

    def test_09_histogram(self):

        result = generate_histogram(
            self.df,
            column="Salary",
            bins=5,
            show_mean=True,
            show_median=True
        )

        self.assertEqual(
            result["chart_type"], "histogram"
        )

        self.assertEqual(result["bins"], 5)
        self.assertEqual(result["mean"], 62000)
        self.assertEqual(result["median"], 60000)

        self.assertEqual(
            sum(result["frequencies"]), 5
        )

        self.assert_valid_image(result)

    # TC10 - Box Plot and Outliers

    def test_10_box_plot(self):

        df = pd.DataFrame({
            "Salary": [
                30000, 35000, 40000,
                45000, 50000, 55000,
                60000, 65000, 200000
            ]
        })

        result = generate_box_plot(
            df,
            column="Salary"
        )

        self.assertEqual(result["chart_type"], "box")
        self.assertEqual(result["q1"], 40000)
        self.assertEqual(result["median"], 50000)
        self.assertEqual(result["q3"], 60000)
        self.assertEqual(result["iqr"], 20000)
        self.assertEqual(result["outlier_count"], 1)
        self.assertEqual(result["outliers"], [200000])

        self.assert_valid_image(result)

    # TC11 - Correlation Heatmap

    def test_11_correlation_heatmap(self):

        result = generate_correlation_heatmap(
            self.df,
            columns=["Salary", "Experience"]
        )

        self.assertEqual(result["chart_type"], "heatmap")
        self.assertEqual(result["method"], "pearson")
        self.assertEqual(result["total_columns"], 2)

        self.assertEqual(
            result["correlation_matrix"]["Salary"]["Salary"],
            1.0
        )

        self.assert_valid_image(result)

    # TC12 - Automatic Chart Recommendation

    def test_12_chart_recommendation(self):

        df = self.df.drop(columns=["Employee"])

        result = recommend_charts(
            df,
            max_recommendations=20
        )

        self.assertEqual(
            result["total_recommendations"], 12
        )

        chart_types = {
            item["chart_type"]
            for item in result["recommendations"]
        }

        self.assertEqual(
            chart_types,
            {
                "bar", "pie", "line",
                "scatter", "histogram",
                "box", "heatmap"
            }
        )

        limited_result = recommend_charts(
            df,
            max_recommendations=3
        )

        self.assertEqual(
            limited_result["returned_recommendations"],
            3
        )

    # TC13 - Invalid Column

    def test_13_invalid_column(self):

        with self.assertRaises(ValueError):

            generate_bar_chart(
                self.df,
                x_column="InvalidColumn",
                y_column="Salary"
            )

    # TC14 - Empty Dataset

    def test_14_empty_dataset(self):

        with self.assertRaises(ValueError):

            generate_histogram(
                pd.DataFrame(),
                column="Salary"
            )

    # TC15 - Negative Pie Values

    def test_15_negative_pie_values(self):

        df = pd.DataFrame({
            "Category": ["A", "B"],
            "Sales": [1000, -500]
        })

        with self.assertRaises(ValueError):

            generate_pie_chart(
                df,
                category_column="Category",
                value_column="Sales"
            )

    # TC16 - Invalid Histogram Bins

    def test_16_invalid_bins(self):

        with self.assertRaises(ValueError):

            generate_histogram(
                self.df,
                column="Salary",
                bins=0
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)