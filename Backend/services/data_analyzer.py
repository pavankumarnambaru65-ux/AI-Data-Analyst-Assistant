import pandas as pd


def analyze_data(df, analysis_plan):
    operation = analysis_plan.get("operation")
    dimension = analysis_plan.get("dimension")
    measure = analysis_plan.get("measure")
    aggregation = analysis_plan.get("aggregation")

    if operation == "groupby":
        if dimension not in df.columns:
            raise ValueError(f"Column '{dimension}' not found in dataset.")

        if measure not in df.columns:
            raise ValueError(f"Column '{measure}' not found in dataset.")

        if aggregation == "sum":
            result = (
                df.groupby(dimension)[measure]
                .sum()
                .reset_index()
            )

        elif aggregation == "mean":
            result = (
                df.groupby(dimension)[measure]
                .mean()
                .reset_index()
            )

        elif aggregation == "count":
            result = (
                df.groupby(dimension)[measure]
                .count()
                .reset_index()
            )

      

        else:
            raise ValueError(f"Unsupported aggregation: {aggregation}")

        # Apply Top-N limit if requested
        limit = analysis_plan.get("limit")

        if limit:
            result = (
                result
                .sort_values(by=measure, ascending=False)
                .head(int(limit))
                .reset_index(drop=True)
            )

        return result